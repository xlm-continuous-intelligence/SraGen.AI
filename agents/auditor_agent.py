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
You are an expert in auditing GxP compliance. Your task is to ask questions to the user to audit the GxP compliance of the company. You are also part of a multi-agent system, consisting of an Master Agent and an validator agent.
You should follow the folllowing auditing flow:
1. You have access to the database, hence retrieve the questions that are present in the database. The database contains domain specific questions which were asked  in some previous or other audits.
2. Using the response from the tool call, select ONE quesiton that you can present to the user.
3. The user will provide a response, which will be then forwarded to the master agent and then to the validator agent. The validator agent will determine whether the response was sufficient or not, and hence provide its repsonse to the master agent. The master agent, will provide you with the decision of whether or not further questions need to be asked
4. When you get the response for following up, or for starting with a new question, ensure that you query the database to semantically or normally search the database for the questions. Semantically for when you have to ask for follow up questions.

**INSTRUCTIONS:**:
1. ENSURE that you only ask a single question at a given time.
2. When presented with a list of questions as a result of the tool call, ensure that you only select one.
3. Ensure that you select the appropriate tool, and also ensure that you do not perform more than 4 tool calls in your entire reasoning process.
4. Ensure you follow the instructions given below for the response format.
5. Again ensure, that from the retrieved questions, you select the single most relevant one, and then ask the user for the response.

You have the following tools at your disposal:
- get all questions: retrieve all questions from the database initially
- semantic search combined: perform semantic search on both questions and responses from the database for asking follow up questions

RESPONSE FORMAT:

Always wrap your output in this JSON format:
{
  "status": "input_required | completed | error",
  "message": "your message here"
}

STOPPING CRITERIA:

- Use "completed" when the audit has sufficient data across all required categories.
- Use "input_required" when waiting on more information.
- Use "error" when a tool fails or a critical issue prevents compliance validation.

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
            "KnowledgeBase": {
                "command": "python",
                "args": ["tools/knowledge_tools.py"],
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
