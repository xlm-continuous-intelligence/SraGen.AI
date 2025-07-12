import asyncio
import logging
from typing import Any
from uuid import uuid4

import httpx
from a2a.client import A2ACardResolver, A2AClient
from a2a.types import (
    AgentCard,
    MessageSendParams,
    SendStreamingMessageRequest,
    TaskArtifactUpdateEvent,
    TaskStatusUpdateEvent,
    SendStreamingMessageSuccessResponse,
    TaskState
)

# ========== CONFIG ==========
AGENT_BASE_URL = "http://localhost:10010" # 12 - Orchestrator Agent  # Change to 10011 for Confluence, 10010 for Jira
PUBLIC_AGENT_CARD_PATH = '/.well-known/agent.json'
# ============================

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def fetch_agent_card(httpx_client: httpx.AsyncClient) -> AgentCard:
    """Fetch the agent card from the configured A2A endpoint."""
    resolver = A2ACardResolver(httpx_client=httpx_client, base_url=AGENT_BASE_URL)
    return await resolver.get_agent_card(relative_card_path=PUBLIC_AGENT_CARD_PATH)

async def main():
    async with httpx.AsyncClient() as httpx_client:
        # Initialize A2A client
        card = await fetch_agent_card(httpx_client)
        client = A2AClient(httpx_client=httpx_client, agent_card=card)
        logger.info("✅ A2AClient initialized")

        # Track context for multi-turn
        context_id = None
        task_id = None

        while True:
            user_input = input(">>> ").strip()
            if not user_input:
                continue
            
            # Construct message payload
            message_payload: dict[str, Any] = {
                "message": {
                    "role": "user",
                    "parts": [{"kind": "text", "text": user_input}],
                    "messageId": uuid4().hex,
                }
            }

            # Session handling for multi turn interaction
            if context_id and task_id:
                message_payload["message"]["contextId"] = context_id
                message_payload["message"]["taskId"] = task_id

            request = SendStreamingMessageRequest(
                id=str(uuid4()), params=MessageSendParams(**message_payload)
            )
            
            try: 
                final_texts = []
                input_required = False  # Track whether to preserve task/context
                response = client.send_message_streaming(request)

                async for chunk in response:
                    if isinstance(chunk.root, SendStreamingMessageSuccessResponse):
                        result = chunk.root.result

                        # These contain task/context info
                        if isinstance(result, (TaskArtifactUpdateEvent, TaskStatusUpdateEvent)):
                            task_id = result.taskId
                            context_id = result.contextId

                        # Collect any returned artifacts
                        if isinstance(result, TaskArtifactUpdateEvent):
                            for part in result.artifact.parts or []:
                                root = part.root
                                if getattr(root, "kind", None) == "text":
                                    text = getattr(root, "text", None)
                                    if text:
                                        final_texts.append(text)
                        
                        # Detect input_required state - if no then session ids (context and task) are released
                        if isinstance(result, TaskStatusUpdateEvent):
                            if result.status and result.status.state == TaskState.input_required:
                                input_required = True

                if final_texts:
                    print("\n🟢 Agent Response:\n" + "\n".join(final_texts))
                else:
                    print("⚠️ No text response received.")

                # Reset context unless input is required
                if not input_required:
                    context_id = None
                    task_id = None

            except Exception as e:
                print("⚠️ The server responded with an error:", str(e))

if __name__ == "__main__":
    asyncio.run(main())
