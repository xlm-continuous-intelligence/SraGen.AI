import asyncio
import os
from datetime import datetime
from typing import Dict, List, Optional
from uuid import UUID

import motor.motor_asyncio
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

# MongoDB Atlas connection
MONGO_CONNECTION_STRING = "mongodb+srv://varun2:L4L8wSuoFyfEHgYV@cluster0.gifyoad.mongodb.net/?retryWrites=true&w=majority&appName=Cluster0"
DATABASE_NAME = "sragen_db"

# Initialize MongoDB client
client = motor.motor_asyncio.AsyncIOMotorClient(MONGO_CONNECTION_STRING)
db = client[DATABASE_NAME]
collection = db.chats

# In-memory storage for pending chats (will be saved every 30 seconds)
pending_chats: Dict[str, List[Dict]] = {}

# FastAPI app
app = FastAPI(title="Chat Server", version="1.0.0")

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Allows all origins
    allow_credentials=True,
    allow_methods=["*"],  # Allows all methods
    allow_headers=["*"],  # Allows all headers
)


class ChatMessage(BaseModel):
    type: str  # "question" or "answer"
    message: str


class ChatRequest(BaseModel):
    session_id: str
    chat: ChatMessage


class ChatDocument(BaseModel):
    session_id: str
    chats: List[ChatMessage]
    created_at: datetime
    updated_at: datetime


async def save_session_chats_to_db(session_id: str):
    """Save pending chats for a specific session to MongoDB"""
    try:
        if session_id not in pending_chats or not pending_chats[session_id]:
            return {"message": "No pending chats to save", "session_id": session_id}
        
        chats_to_save = pending_chats[session_id]
        
        # Check if document exists
        existing_doc = await collection.find_one({"session_id": session_id})
        
        if existing_doc:
            # Update existing document
            await collection.update_one(
                {"session_id": session_id},
                {
                    "$push": {"chats": {"$each": chats_to_save}},
                    "$set": {"updated_at": datetime.utcnow()}
                }
            )
        else:
            # Create new document
            new_doc = {
                "session_id": session_id,
                "chats": chats_to_save,
                "created_at": datetime.utcnow(),
                "updated_at": datetime.utcnow()
            }
            await collection.insert_one(new_doc)
        
        # Remove from pending chats
        saved_count = len(chats_to_save) | 0
        del pending_chats[session_id]
        
        return {
            "message": f"Successfully saved {saved_count} chats to database",
            "session_id": session_id,
            "saved_count": saved_count
        }
        
    except Exception as e:
        print(f"Error saving chats to database: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.on_event("startup")
async def startup_event():
    """Test MongoDB connection on startup"""
    try:
        # Test connection
        await client.admin.command('ping')
        print("Connected to MongoDB successfully!")
        
    except Exception as e:
        print(f"Error connecting to MongoDB: {e}")


@app.on_event("shutdown")
async def shutdown_event():
    """Close MongoDB connection"""
    client.close()
    print("MongoDB connection closed.")


@app.post("/chat")
async def add_chat(chat_request: ChatRequest):
    """Add a new chat message"""
    try:
        session_id = chat_request.session_id
        chat_data = {
            "type": chat_request.chat.type,
            "message": chat_request.chat.message,
            "timestamp": datetime.utcnow()
        }
        
        # Add to pending chats
        if session_id not in pending_chats:
            pending_chats[session_id] = []
        
        pending_chats[session_id].append(chat_data)
        
        return {"message": "Chat added successfully", "session_id": session_id}
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/chat/{session_id}/save")
async def save_chat_session(session_id: str):
    """Manually save pending chats for a session to database"""
    return await save_session_chats_to_db(session_id)


@app.get("/chat/{session_id}")
async def get_chat_history(session_id: str):
    """Get chat history for a session"""
    try:
        # Get from database
        doc = await collection.find_one({"session_id": session_id})
        
        if not doc:
            return {"session_id": session_id, "chats": []}
        
        # Also include pending chats
        all_chats = doc.get("chats", [])
        if session_id in pending_chats:
            all_chats.extend(pending_chats[session_id])
        
        return {
            "session_id": session_id,
            "chats": all_chats,
            "created_at": doc.get("created_at"),
            "updated_at": doc.get("updated_at")
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/sessions")
async def get_all_sessions():
    """Get all chat sessions"""
    try:
        sessions = await collection.find({}, {"session_id": 1, "created_at": 1, "updated_at": 1}).to_list(length=None)
        return {"sessions": sessions}
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.delete("/chat/{session_id}")
async def delete_chat_session(session_id: str):
    """Delete a chat session"""
    try:
        # Delete from database
        result = await collection.delete_one({"session_id": session_id})
        
        # Remove from pending chats
        if session_id in pending_chats:
            del pending_chats[session_id]
        
        if result.deleted_count == 0:
            raise HTTPException(status_code=404, detail="Session not found")
        
        return {"message": "Session deleted successfully"}
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/")
async def root():
    return {"message": "Chat Server is running!", "pending_chats": len(pending_chats)}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=10000) 