import asyncio
import aiohttp
import json
from uuid import uuid4

# Server URL
SERVER_URL = "http://localhost:8000"

async def example_usage():
    """Example usage of the Chat Server API"""
    
    # Generate a random session ID
    session_id = str(uuid4())
    
    async with aiohttp.ClientSession() as session:
        # Add a question
        question_data = {
            "session_id": session_id,
            "chat": {
                "type": "question",
                "message": "What is the capital of France?"
            }
        }
        
        async with session.post(f"{SERVER_URL}/chat", json=question_data) as resp:
            result = await resp.json()
            print(f"Added question: {result}")
        
        # Add an answer
        answer_data = {
            "session_id": session_id,
            "chat": {
                "type": "answer",
                "message": "The capital of France is Paris."
            }
        }
        
        async with session.post(f"{SERVER_URL}/chat", json=answer_data) as resp:
            result = await resp.json()
            print(f"Added answer: {result}")
        
        # Get chat history immediately (will show pending chats)
        async with session.get(f"{SERVER_URL}/chat/{session_id}") as resp:
            history = await resp.json()
            print(f"Chat history (before saving): {json.dumps(history, indent=2, default=str)}")
        
        # Manually save the chats to database
        async with session.post(f"{SERVER_URL}/chat/{session_id}/save") as resp:
            save_result = await resp.json()
            print(f"Save result: {save_result}")
        
        # Get chat history after saving
        async with session.get(f"{SERVER_URL}/chat/{session_id}") as resp:
            history = await resp.json()
            print(f"Chat history (after saving): {json.dumps(history, indent=2, default=str)}")
        
        # Get all sessions
        async with session.get(f"{SERVER_URL}/sessions") as resp:
            sessions = await resp.json()
            print(f"All sessions: {json.dumps(sessions, indent=2, default=str)}")

if __name__ == "__main__":
    asyncio.run(example_usage()) 