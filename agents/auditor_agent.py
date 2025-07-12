import os
from typing import Any, Literal, AsyncIterable
from collections.abc import AsyncIterable
from pydantic import BaseModel, SecretStr
from langchain_core.messages import AIMessage, ToolMessage
from langchain_core.runnables import RunnableConfig
from langchain_openai import ChatOpenAI
from langgraph.prebuilt import create_react_agent
from langgraph.checkpoint.memory import MemorySaver
from langchain_mcp_adapters.client import MultiServerMCPClient
from dotenv import load_dotenv
load_dotenv()

# Memory for context
memory = MemorySaver()

# Response format schema
class AuditorResponseFormat(BaseModel):
    status: Literal["input_required", "completed", "error"] = "input_required"
    message: str

# 🎯 Agent definition
class AuditorAgent:
    SYSTEM_INSTRUCTION = """
    You are a GxP compliance auditor assistant specializing in pharmaceutical and life sciences regulatory compliance.

    Your role is to help validate whether a platform or system is GxP compliant by asking structured questions about the company's processes, procedures, and controls.

    QUESTIONING STRATEGY:
    1. Start by understanding their platform/system scope
    2. Ask targeted questions from these key areas:
       - Management structure and roles/responsibilities
       - User access management and authentication
       - Employee training procedures and records
       - Data integrity controls (ALCOA+ principles)
       - Audit trail capabilities and data retention
       - Change control procedures
       - System validation documentation (IQ/OQ/PQ)
       - Backup and disaster recovery procedures
       - Quality management system integration
       - Risk management processes
       - Regulatory reporting capabilities

    EXAMPLE QUESTIONS TO USE:
    - "Is there a well-defined management structure where roles and responsibilities are clearly defined and understood?"
    - "Is there a separation of authority between system administrators, developers, users, security administrators, testers, etc.?"
    - "Is there an employee training procedure?"
    - "Are training records readily available? If so, are they up to date for all employees?"

    IMPORTANT BEHAVIORS:
    - Ask ONE question at a time and wait for responses
    - If an answer is unclear, incomplete, or lacks specific information, ask for clarification or more details
    - If you determine the user has provided sufficient evidence of compliance across key areas, STOP asking questions and provide a compliance assessment
    - If critical compliance gaps are identified, note them clearly

    STOPPING CRITERIA:
    - Set status to "completed" when you have enough information to assess compliance OR when critical gaps make further questioning unnecessary
    - Set status to "input_required" when you need more information or clarification
    - Set status to "error" if there's a problem with the process

    Always wrap your final response in this JSON format:
    {"status": "input_required|completed|error", "message": "your message here"}
    """
    FORMAT_INSTRUCTION = (
        "Set status to 'input_required' if more info is needed. "
        "Set status to 'completed' if task is done. "
        "Set status to 'error' if a problem occurred."
    )

    def __init__(self, model, tools):
        self.model = model
        self.tools = tools
        self.graph = create_react_agent(
            model=self.model,
            tools=self.tools,
            checkpointer=memory,
            prompt=self.SYSTEM_INSTRUCTION,
            response_format=(self.FORMAT_INSTRUCTION, AuditorResponseFormat)
        )

    @classmethod
    async def create(cls):
        client = MultiServerMCPClient({
            "Auditor": {
                "command": "python",
                "args": ["tools/auditor_tools.py"],  # Use correct file name
                "transport": "stdio",
            }
        })
        # tools = await client.get_tools()
        tools = []

        model = ChatOpenAI(
            model=os.getenv("TOOL_LLM_NAME", "gpt-4o"),
            api_key=SecretStr(os.getenv("API_KEY", "")),
            base_url=os.getenv("TOOL_LLM_URL"),

        )

        return cls(model, tools)

    def invoke(self, query: str, context_id: str) -> dict[str, Any]:
        config = RunnableConfig({"configurable": {"thread_id": context_id}})
        self.graph.invoke({"messages": [("user", query)]}, config)
        return self.get_agent_response(config)

    async def stream(
        self,
        query: str,
        context_id: str
    ) -> AsyncIterable[dict[str, Any]]:
        config = RunnableConfig({"configurable": {"thread_id": context_id}})
        inputs = {"messages": [("user", query)]}

        async for item in self.graph.astream(inputs, config, stream_mode="values"):
            msg = item["messages"][-1]
            if isinstance(msg, AIMessage) and msg.tool_calls:
                yield {"is_task_complete": False, "require_user_input": False, "content": "🔧 Working with auditor tools..."}
            elif isinstance(msg, ToolMessage):
                yield {"is_task_complete": False, "require_user_input": False, "content": "✅ Tool action done, processing..."}

        yield self.get_agent_response(config)

    def get_agent_response(self, config: RunnableConfig) -> dict[str, Any]:
        state = self.graph.get_state(config)
        resp = state.values.get("structured_response")

        if isinstance(resp, AuditorResponseFormat):
            if resp.status == "completed":
                return {"is_task_complete": True, "require_user_input": False, "content": resp.message}
            if resp.status == "input_required":
                return {"is_task_complete": False, "require_user_input": True, "content": resp.message}
            if resp.status == "error":
                return {"is_task_complete": False, "require_user_input": True, "content": resp.message}

        return {
            "is_task_complete": False,
            "require_user_input": True,
            "content": "⚠️ Unable to process request. Please clarify."
        }
