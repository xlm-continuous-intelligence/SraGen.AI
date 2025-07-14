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
class ValidatorResponseFormat(BaseModel):
    status: Literal["input_required", "completed", "error"] = "input_required"
    message: str
    score: int  # 1-5 rating scale
    needs_followup: bool
    followup_count: int = 0  # 0-2 follow-up attempts
    request_evidence: bool = False
    next_action: Literal["followup_question", "next_question", "request_evidence"]
    question: str

# 🎯 Agent definition
class ValidatorAgent:
    SYSTEM_INSTRUCTION = """
    You are a Validator Agent working within a Master Agent system for GxP compliance auditing.
    You will be given the response from the user, and you will need to validate the response against the knowledge base. Once you reach the conclusion, you need to forward your response to the master agent.
    You may also be given the history of the previous responses, evaluate all the responses till now and provide your feedback to the master agent. If you feel that any evidence is required, you can ask for it.

    Additionally, you can randonly ask for evidence from the user, even if the response is sufficient.

    You have the following tools at your disposal:
    - semantic search combined: perform semantic search on both questions and responses from the database for asking follow up questions

    **INSTRUCTIONS:**
    1. Compare the response with the knowledge base, and provide a score between 1 and 5, based on the response.
    2. If the response is not sufficient, provide the feedback to the master agent, and ask for a follow up question.
    3. If the followup_count is 2, and the response is not sufficient, provide the feedback to the master agent, and ask for a new question. Score it accordingly.

    Also ensure that you do not perform tool calls more than 4 times.

    Rank the response quality on a scale of 1-5:
       - 1: Critical issue (non-compliant, severe gaps)
       - 2: Major issue (significant compliance concerns)
       - 3: Minor issue (needs improvement, minor gaps)
       - 4: Recommendations (acceptable but could be enhanced)
       - 5: Satisfactory (meets compliance requirements)
       
    RESPONSE EVALUATION CRITERIA:
    - Completeness: Does the response address all aspects of the question?
    - Accuracy: Is the information technically correct and compliant?
    - Evidence: Are proper documentation/procedures referenced wheerever required?
    - Specificity: Are concrete examples and details provided?
    - Compliance: Does it meet GxP regulatory requirements?

    
    **VALIDATION OUTPUT FORMAT:**
    Always provide structured validation including:
    - Score (1-5) based on knowledge base comparison
    - Specific gaps identified using knowledge base benchmarks
    - Follow-up recommendations based on knowledge base patterns
    - Evidence requirements aligned with knowledge base standards
    - Based on the response, provide the question that was asked
    """
    FORMAT_INSTRUCTION = (
        "Set status to 'input_required' if more info is needed. "
        "Set status to 'completed' if task is done. "
        "Set status to 'error' if a problem occurred. "
        "Always include score (1-5), needs_followup (true/false), followup_count (0-2), "
        "request_evidence (true/false), and next_action (followup_question|next_question|request_evidence)."
        "Based on the response, provide the question that was asked"
    )

    def __init__(self, model, tools):
        self.model = model
        self.tools = tools
        self.graph = create_react_agent(
            model=self.model,
            tools=self.tools,
            checkpointer=memory,
            prompt=self.SYSTEM_INSTRUCTION,
            response_format=(self.FORMAT_INSTRUCTION, ValidatorResponseFormat)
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
                yield {"is_task_complete": False, "require_user_input": False, "content": "🔧 Working with Jira tools..."}
            elif isinstance(msg, ToolMessage):
                yield {"is_task_complete": False, "require_user_input": False, "content": "✅ Tool action done, processing..."}

        yield self.get_agent_response(config)

    def get_agent_response(self, config: RunnableConfig) -> dict[str, Any]:
        state = self.graph.get_state(config)
        resp = state.values.get("structured_response")

        if isinstance(resp, ValidatorResponseFormat):
            base_response = {
                "score": resp.score,
                "needs_followup": resp.needs_followup,
                "followup_count": resp.followup_count,
                "request_evidence": resp.request_evidence,
                "next_action": resp.next_action,
                "content": resp.message,
                "question": resp.question
            }
            
            if resp.status == "completed":
                return {**base_response, "is_task_complete": True, "require_user_input": False}
            if resp.status == "input_required":
                return {**base_response, "is_task_complete": False, "require_user_input": True}
            if resp.status == "error":
                return {**base_response, "is_task_complete": False, "require_user_input": True}

        return {
            "is_task_complete": False,
            "require_user_input": True,
            "content": "⚠️ Unable to process request. Please clarify.",
            "score": 0,
            "needs_followup": True,
            "followup_count": 0,
            "request_evidence": False,
            "next_action": "followup_question"
        }
