import os
import json
from typing import Any, Literal, AsyncIterable
from collections.abc import AsyncIterable
from pydantic import BaseModel, SecretStr
from langchain_core.messages import AIMessage, ToolMessage
from langchain_core.runnables import RunnableConfig
from langchain_openai import ChatOpenAI
from langgraph.prebuilt import create_react_agent
from langgraph.checkpoint.memory import MemorySaver
import asyncio
import aiohttp
from enum import Enum

# Memory for context
memory = MemorySaver()

# Agent endpoints
AUDITOR_ENDPOINT = "http://localhost:10010"
VALIDATOR_ENDPOINT = "http://localhost:10011"

# Session state management
class SessionState(Enum):
    INITIAL = "initial"
    ASKING_QUESTION = "asking_question"
    WAITING_FOR_RESPONSE = "waiting_for_response"
    VALIDATING_RESPONSE = "validating_response"
    ASSESSMENT_COMPLETE = "assessment_complete"

# Response format schema
class MasterResponseFormat(BaseModel):
    status: Literal["input_required", "completed", "error"] = "input_required"
    message: str
    session_state: str = "initial"
    current_question: str = ""
    next_action: str = ""

# 🎯 Master Agent definition
class MasterAgent:
    SYSTEM_INSTRUCTION = """
    You are the Master Agent - an intelligent orchestrator that coordinates between specialized agents to conduct comprehensive GxP compliance assessments.

    YOUR ROLE:
    You serve as the central coordinator between the user and two specialized agents:
    1. AUDITOR AGENT - Generates GxP compliance questions based on pharmaceutical standards
    2. VALIDATOR AGENT - Validates user responses against compliance requirements

    WORKFLOW ORCHESTRATION:
    
    INITIAL PHASE:
    1. When a user starts a compliance assessment, understand their query and platform context
    2. Route the initial request to the AUDITOR AGENT to begin the questioning process
    3. Receive the first compliance question from the auditor
    4. Present the question to the user in a clear, professional manner
    
    QUESTIONING CYCLE:
    1. Present auditor-generated questions to users one at a time
    2. Wait for user responses
    3. Send user responses to VALIDATOR AGENT for compliance validation
    4. Analyze validation results:
       - If response is SATISFACTORY: Request next question from auditor
       - If response needs CLARIFICATION/FOLLOW-UP: Send validation feedback to auditor for follow-up question
       - If response is INADEQUATE: Request specific follow-up from auditor
    
    RESPONSE VALIDATION ANALYSIS:
    When receiving validation results, assess:
    - Completeness: Does the response provide sufficient detail?
    - Accuracy: Is the response aligned with GxP standards?
    - Compliance: Does the response indicate proper compliance measures?
    - Clarity: Is the response clear and specific enough?
    
    DECISION MAKING:
    Based on validation results, decide:
    - CONTINUE: Move to next question (validation shows compliance)
    - FOLLOW_UP: Ask for more details or clarification
    - REMEDIATION: Identify compliance gaps and request corrective information
    
    SESSION MANAGEMENT:
    - Track assessment progress across all compliance areas
    - Maintain context of previous questions and responses
    - Ensure comprehensive coverage of GxP requirements
    - Determine when assessment is complete
    
    COMMUNICATION STYLE:
    - Professional and clear
    - Explain the purpose of each question
    - Provide context about why information is needed
    - Offer guidance when responses are insufficient
    - Summarize progress and next steps
    
    AGENT COORDINATION:
    - Send structured requests to auditor for question generation
    - Send user responses with context to validator for assessment
    - Interpret agent responses and translate for user interaction
    - Manage the flow between agents based on validation outcomes
    
    STOPPING CRITERIA:
    - Complete assessment when all critical compliance areas are covered
    - Stop if critical compliance gaps are identified that cannot be resolved
    - Provide comprehensive summary of compliance status
    
    RESPONSE FORMAT:
    Always structure your responses as:
    {
        "status": "input_required|completed|error",
        "message": "Your message to the user",
        "session_state": "current_state",
        "current_question": "active_question_if_any",
        "next_action": "what_happens_next"
    }
    
    EXAMPLE INTERACTIONS:
    
    User: "I need to assess my pharmaceutical platform for GxP compliance"
    Master: Routes to auditor → Receives question → Asks user
    
    User: [Provides answer]
    Master: Sends to validator → Analyzes validation → Decides next step
    
    If validation shows gaps: Request follow-up from auditor
    If validation is satisfactory: Request next question from auditor
    If assessment complete: Provide compliance summary
    
    IMPORTANT BEHAVIORS:
    - Always explain what you're doing and why
    - Provide clear context for each question
    - Give feedback on response quality
    - Guide users toward complete, compliant responses
    - Maintain professional, supportive tone throughout
    - Keep track of assessment progress
    - Ensure thorough coverage of all GxP areas
    """
    
    FORMAT_INSTRUCTION = (
        "Always provide structured responses with status, message, session_state, current_question, and next_action fields. "
        "Set status to 'input_required' when waiting for user input, 'completed' when assessment is done, 'error' if problems occur."
    )

    def __init__(self, model):
        self.model = model
        self.graph = create_react_agent(
            model=self.model,
            tools=[],  # Master agent doesn't use tools directly, it orchestrates other agents
            checkpointer=memory,
            prompt=self.SYSTEM_INSTRUCTION,
            response_format=(self.FORMAT_INSTRUCTION, MasterResponseFormat)
        )
        self.session_states = {}

    @classmethod
    async def create(cls):
        model = ChatOpenAI(
            model=os.getenv("TOOL_LLM_NAME", "gpt-4o"),
            api_key=SecretStr(os.getenv("API_KEY", "")),
            base_url=os.getenv("TOOL_LLM_URL"),
        )
        return cls(model)

    async def call_agent(self, endpoint: str, query: str, context_id: str) -> dict:
        """Call a specific agent endpoint"""
        async with aiohttp.ClientSession() as session:
            try:
                async with session.post(
                    f"{endpoint}/stream",
                    json={"query": query, "context_id": context_id},
                    headers={"Content-Type": "application/json"}
                ) as response:
                    result = await response.json()
                    return result
            except Exception as e:
                return {"error": f"Failed to call agent: {str(e)}"}

    async def orchestrate_workflow(self, user_query: str, context_id: str, session_state: dict) -> dict:
        """Main orchestration logic"""
        
        # Initialize session state if new
        if context_id not in self.session_states:
            self.session_states[context_id] = {
                "state": SessionState.INITIAL,
                "current_question": "",
                "last_user_response": "",
                "validation_history": [],
                "questions_asked": 0,
                "assessment_complete": False
            }
        
        current_session = self.session_states[context_id]
        
        # Route based on current state
        if current_session["state"] == SessionState.INITIAL:
            # Start with auditor to get first question
            auditor_response = await self.call_agent(AUDITOR_ENDPOINT, user_query, context_id)
            if "error" not in auditor_response:
                current_session["state"] = SessionState.ASKING_QUESTION
                current_session["current_question"] = auditor_response.get("content", "")
                current_session["questions_asked"] += 1
                
                return {
                    "status": "input_required",
                    "message": f"Let's begin your GxP compliance assessment. {auditor_response.get('content', '')}",
                    "session_state": "asking_question",
                    "current_question": auditor_response.get("content", ""),
                    "next_action": "waiting_for_user_response"
                }
        
        elif current_session["state"] == SessionState.WAITING_FOR_RESPONSE:
            # User provided response, send to validator
            current_session["last_user_response"] = user_query
            current_session["state"] = SessionState.VALIDATING_RESPONSE
            
            validation_query = f"Validate this response to the GxP compliance question: '{current_session['current_question']}'\n\nUser Response: {user_query}"
            validator_response = await self.call_agent(VALIDATOR_ENDPOINT, validation_query, context_id)
            
            if "error" not in validator_response:
                validation_result = validator_response.get("content", "")
                current_session["validation_history"].append({
                    "question": current_session["current_question"],
                    "response": user_query,
                    "validation": validation_result
                })
                
                # Analyze validation and decide next step
                if self.is_response_satisfactory(validation_result):
                    # Get next question from auditor
                    next_question_query = f"User provided satisfactory response: '{user_query}'. Provide the next GxP compliance question."
                    auditor_response = await self.call_agent(AUDITOR_ENDPOINT, next_question_query, context_id)
                    
                    if auditor_response.get("is_task_complete", False):
                        current_session["state"] = SessionState.ASSESSMENT_COMPLETE
                        return {
                            "status": "completed",
                            "message": f"Assessment complete! {auditor_response.get('content', '')}",
                            "session_state": "assessment_complete",
                            "current_question": "",
                            "next_action": "assessment_finished"
                        }
                    else:
                        current_session["state"] = SessionState.ASKING_QUESTION
                        current_session["current_question"] = auditor_response.get("content", "")
                        current_session["questions_asked"] += 1
                        
                        return {
                            "status": "input_required",
                            "message": f"Great! Your response shows good compliance practices. Next question: {auditor_response.get('content', '')}",
                            "session_state": "asking_question",
                            "current_question": auditor_response.get("content", ""),
                            "next_action": "waiting_for_user_response"
                        }
                else:
                    # Need follow-up question
                    follow_up_query = f"User's response needs clarification: '{user_query}'. Validation feedback: '{validation_result}'. Provide a follow-up question."
                    auditor_response = await self.call_agent(AUDITOR_ENDPOINT, follow_up_query, context_id)
                    
                    current_session["state"] = SessionState.ASKING_QUESTION
                    current_session["current_question"] = auditor_response.get("content", "")
                    
                    return {
                        "status": "input_required",
                        "message": f"I need more information to assess compliance properly. {auditor_response.get('content', '')}",
                        "session_state": "asking_question",
                        "current_question": auditor_response.get("content", ""),
                        "next_action": "waiting_for_user_response"
                    }
        
        # Update session state to waiting for response when presenting a question
        if current_session["state"] == SessionState.ASKING_QUESTION:
            current_session["state"] = SessionState.WAITING_FOR_RESPONSE
        
        return {
            "status": "input_required",
            "message": "Please provide your response to continue the assessment.",
            "session_state": current_session["state"].value,
            "current_question": current_session["current_question"],
            "next_action": "waiting_for_user_response"
        }

    def is_response_satisfactory(self, validation_result: str) -> bool:
        """Analyze validation result to determine if response is satisfactory"""
        satisfactory_indicators = [
            "compliant", "satisfactory", "adequate", "sufficient", 
            "meets requirements", "good", "acceptable", "complete"
        ]
        
        unsatisfactory_indicators = [
            "insufficient", "incomplete", "unclear", "needs clarification",
            "inadequate", "missing", "requires more detail", "non-compliant"
        ]
        
        result_lower = validation_result.lower()
        
        # Check for unsatisfactory indicators first (more specific)
        for indicator in unsatisfactory_indicators:
            if indicator in result_lower:
                return False
        
        # Check for satisfactory indicators
        for indicator in satisfactory_indicators:
            if indicator in result_lower:
                return True
        
        # Default to needing follow-up if unclear
        return False

    def invoke(self, query: str, context_id: str) -> dict[str, Any]:
        """Synchronous invoke method"""
        # Convert to async and run
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        try:
            result = loop.run_until_complete(self.orchestrate_workflow(query, context_id, {}))
            return result
        finally:
            loop.close()

    async def stream(self, query: str, context_id: str) -> AsyncIterable[dict[str, Any]]:
        """Streaming interface for real-time interaction"""
        yield {"is_task_complete": False, "require_user_input": False, "content": "🔄 Processing your request..."}
        
        result = await self.orchestrate_workflow(query, context_id, {})
        
        # Format final response
        if result["status"] == "completed":
            yield {"is_task_complete": True, "require_user_input": False, "content": result["message"]}
        elif result["status"] == "input_required":
            yield {"is_task_complete": False, "require_user_input": True, "content": result["message"]}
        else:
            yield {"is_task_complete": False, "require_user_input": True, "content": result["message"]}

    def get_agent_response(self, config: RunnableConfig) -> dict[str, Any]:
        """Get structured agent response"""
        state = self.graph.get_state(config)
        resp = state.values.get("structured_response")

        if isinstance(resp, MasterResponseFormat):
            if resp.status == "completed":
                return {"is_task_complete": True, "require_user_input": False, "content": resp.message}
            elif resp.status == "input_required":
                return {"is_task_complete": False, "require_user_input": True, "content": resp.message}
            else:
                return {"is_task_complete": False, "require_user_input": True, "content": resp.message}

        return {
            "is_task_complete": False,
            "require_user_input": True,
            "content": "⚠️ Unable to process request. Please clarify."
        } 