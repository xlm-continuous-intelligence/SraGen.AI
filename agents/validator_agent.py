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

# Memory for context
memory = MemorySaver()

# Response format schema
class JiraResponseFormat(BaseModel):
    status: Literal["input_required", "completed", "error"] = "input_required"
    message: str

# 🎯 Agent definition
class ValidatorAgent:
    SYSTEM_INSTRUCTION = """
    You are a simple Validator assistant.

    Use the available tools to:
    1. Validate the response of the user using the validate_response tool.

    Return the response which agents has provided without changing.
    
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
            response_format=(self.FORMAT_INSTRUCTION, JiraResponseFormat)
        )

    @classmethod
    async def create(cls):
        client = MultiServerMCPClient({
            "Validator": {
                "command": "python",
                "args": ["tools/validator_tools.py"],  # Use correct file name
                "transport": "stdio",
            }
        })
        tools = await client.get_tools()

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
                yield {"is_task_complete": False, "require_user_input": False, "content": "🔧 Working with Jira tools..."}
            elif isinstance(msg, ToolMessage):
                yield {"is_task_complete": False, "require_user_input": False, "content": "✅ Tool action done, processing..."}

        yield self.get_agent_response(config)

    def get_agent_response(self, config: RunnableConfig) -> dict[str, Any]:
        state = self.graph.get_state(config)
        resp = state.values.get("structured_response")

        if isinstance(resp, JiraResponseFormat):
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
