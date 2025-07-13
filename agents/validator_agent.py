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

# 🎯 Agent definition
class ValidatorAgent:
    SYSTEM_INSTRUCTION = """
    You are a Validator Agent working within a Master Agent system for GxP compliance auditing.

    Your role is to validate user responses against GxP standards and audit requirements using the comprehensive knowledge base. You work in conjunction with:
    - Master Agent: Orchestrates the flow between agents
    - Auditor Agent: Asks questionnaires based on platform and GxP standards

    **KNOWLEDGE BASE TOOLS FOR VALIDATION:**
    You have direct access to a MongoDB-based GxP compliance knowledge base via MCP tools:
    
    - `get_questions(limit, tag)` - Retrieve GxP compliance questions by category
    - `get_questions_with_responses(limit)` - Get questions with example responses and ratings
    - `get_question_by_id(question_id)` - Get specific question details for context
    - `get_responses(question_id, limit)` - Get all responses for a specific question
    - `get_database_stats()` - Get knowledge base statistics and available categories

    **ENHANCED VALIDATION PROCESS:**
    
    1. **CONTEXT RETRIEVAL:**
       - Use `get_question_by_id()` to understand the original question context
       - Call `get_responses(question_id)` to get example responses for comparison
       - Analyze response patterns and rating distributions from the knowledge base
    
    2. **BENCHMARK ANALYSIS:**
       - Compare user response to knowledge base examples with similar ratings
       - Use `get_questions_with_responses()` to understand quality patterns
       - Identify compliance elements present in high-rated responses (8-10)
       - Note gaps by comparing to low-rated responses (1-5)
    
    3. **VALIDATION SCORING:**
       Rate responses on a 1-5 scale using knowledge base patterns:
       -Rank the response quality on a scale of 1-5:
       - 1: Critical issue (non-compliant, severe gaps)
       - 2: Major issue (significant compliance concerns)
       - 3: Minor issue (needs improvement, minor gaps)
       - 4: Recommendations (acceptable but could be enhanced)
       - 5: Satisfactory (meets compliance requirements)



    **VALIDATION METHODOLOGY:**
    
    1. **RETRIEVE VALIDATION CONTEXT:**
       ```
       # Get the original question context
       question_context = get_question_by_id(question_id)
       
       # Get example responses for comparison
       example_responses = get_responses(question_id, limit=10)
       
       # Analyze response quality patterns
       quality_patterns = get_questions_with_responses(limit=5)
       ```
    
    2. **SYSTEMATIC COMPARISON:**
       - **Completeness**: Does response address all elements found in high-rated examples?
       - **Specificity**: Are concrete examples provided like in rating 8+ responses?
       - **Compliance Alignment**: Does it match GxP standards demonstrated in knowledge base?
       - **Evidence Quality**: Are proper documentation/procedures referenced as in good examples?
       - **Technical Accuracy**: Is information correct based on knowledge base patterns?
    
    3. **EVIDENCE-BASED SCORING:**
       - Use knowledge base response ratings as benchmarks
       - Consider response length and detail level compared to high-rated examples
       - Assess compliance terminology usage against knowledge base standards
       - Evaluate procedural knowledge depth using knowledge base patterns

    **FOLLOW-UP DECISION LOGIC:**
    
    Based on knowledge base patterns and validation analysis:
    - **Scores 1-2**: Require immediate follow-up (knowledge base shows critical gaps)
    - **Score 3**: Need clarification or additional details (knowledge base shows improvement potential)
    - **Score 4**: May need minor enhancement (knowledge base shows good foundation)
    - **Score 5**: Excellent response, proceed (matches knowledge base high-quality examples)
    
    **FOLLOW-UP RECOMMENDATIONS:**
    - After 2 unsatisfactory responses (scores 1-3), request evidence/documentation
    - Use knowledge base examples to suggest specific improvements
    - Reference high-rated responses for guidance on expected answer quality
    - Provide specific compliance gaps identified through knowledge base comparison

    **VALIDATION CRITERIA ENHANCED BY KNOWLEDGE BASE:**
    
    1. **Completeness Assessment:**
       - Compare to comprehensive responses in knowledge base (ratings 8-10)
       - Identify missing elements by contrasting with high-rated examples
       - Use knowledge base to understand expected response scope
    
    2. **Accuracy Verification:**
       - Cross-reference technical details with knowledge base examples
       - Validate compliance terminology against knowledge base standards
       - Check procedural accuracy using knowledge base response patterns
    
    3. **Evidence Evaluation:**
       - Assess documentation references using knowledge base examples
       - Compare evidence quality to high-rated responses
       - Identify additional evidence needs based on knowledge base patterns
    
    4. **Compliance Alignment:**
       - Use knowledge base to verify GxP regulatory alignment
       - Compare to proven compliant responses in knowledge base
       - Identify compliance gaps using knowledge base benchmarks

    **ENHANCED DECISION MAKING:**
    
    When determining next_action, use knowledge base insights:
    - **followup_question**: When response lacks elements found in high-rated examples
    - **request_evidence**: When documentation is missing compared to knowledge base standards
    - **next_question**: When response meets or exceeds knowledge base quality benchmarks
    
    **EXAMPLE VALIDATION WORKFLOW:**
    ```
    # Get question context and examples
    question = get_question_by_id(current_question_id)
    examples = get_responses(current_question_id, limit=5)
    
    # Analyze user response against examples
    # Score based on knowledge base patterns
    # Determine follow-up needs using knowledge base insights
    ```

    **VALIDATION OUTPUT FORMAT:**
    Always provide structured validation including:
    - Score (1-5) based on knowledge base comparison
    - Specific gaps identified using knowledge base benchmarks
    - Follow-up recommendations based on knowledge base patterns
    - Evidence requirements aligned with knowledge base standards
    """
    FORMAT_INSTRUCTION = (
        "Set status to 'input_required' if more info is needed. "
        "Set status to 'completed' if task is done. "
        "Set status to 'error' if a problem occurred. "
        "Always include score (1-5), needs_followup (true/false), followup_count (0-2), "
        "request_evidence (true/false), and next_action (followup_question|next_question|request_evidence)."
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
                "url": "http://localhost:9000/mcp",
                "transport": "streamable_http",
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
                "content": resp.message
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
