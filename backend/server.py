import os
import base64
import json
from datetime import datetime
from typing import Dict, List
import httpx

import motor.motor_asyncio
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from dotenv import load_dotenv

load_dotenv()


# MongoDB Atlas connection
MONGO_CONNECTION_STRING = os.getenv("MONGO_CONNECTION_STRING")
DATABASE_NAME = "sragen_db"

# Report Generation Service URL
REPORT_SERVICE_URL = "http://localhost:10001"

# Initialize MongoDB client
client = motor.motor_asyncio.AsyncIOMotorClient(MONGO_CONNECTION_STRING)
db = client[DATABASE_NAME]
collection = db.chats

# In-memory storage for pending chats (will be saved every 30 seconds)
pending_chats: Dict[str, List[Dict]] = {}

# FastAPI app
app = FastAPI(title="Chat Server", version="1.0.0")

# Add CORS middleware
# Origins should be restricted via ALLOWED_ORIGINS env var (comma-separated list)
_allowed_origins = os.getenv("ALLOWED_ORIGINS", "").split(",")
_allowed_origins = [origin.strip() for origin in _allowed_origins if origin.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_origins=_allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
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


class QuestionResponse(BaseModel):
    question: str
    response: str
    rating: int


class ReportRequest(BaseModel):
    session_id: str
    orgName: str
    question_response: List[QuestionResponse]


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
                    "$set": {"updated_at": datetime.utcnow()},
                },
            )
        else:
            # Create new document
            new_doc = {
                "session_id": session_id,
                "chats": chats_to_save,
                "created_at": datetime.utcnow(),
                "updated_at": datetime.utcnow(),
            }
            await collection.insert_one(new_doc)

        # Generate PDF report using the same chats being saved (no extra DB call)
        pdf_generated = False
        pdf_content = None
        try:
            # Read data from the JSON file created by agent executor
            question_response = []
            json_file_path = "agent_output.json"

            if os.path.exists(json_file_path):
                try:
                    with open(json_file_path, "r") as f:
                        json_data = json.load(f)

                    # Convert JSON data to QuestionResponse format
                    question_response.append(
                        {
                            "question": json_data.get("question", ""),
                            "response": json_data.get("response", ""),
                            "rating": (
                                int(json_data.get("score", 5))
                                if str(json_data.get("score", "")).isdigit()
                                else 5
                            ),
                        }
                    )

                    # Clear the JSON file after reading
                    os.remove(json_file_path)
                    print(f"Successfully read and cleared {json_file_path}")

                except (json.JSONDecodeError, FileNotFoundError, Exception) as e:
                    print(f"Error reading JSON file: {e}")
                    question_response = []
            else:
                print(
                    f"JSON file {json_file_path} not found, using empty question_response"
                )

            # # Group questions and answers together from pending_chats
            # for i in range(0, len(chats_to_save), 2):
            #     if i + 1 < len(chats_to_save):
            #         question_chat = chats_to_save[i]
            #         answer_chat = chats_to_save[i + 1]

            #         if question_chat.get("type") == "question" and answer_chat.get("type") == "answer":
            #             question_response.append({
            #                 "question": question_chat.get("message", ""),
            #                 "response": answer_chat.get("message", ""),
            #                 "rating": 5  # Default rating
            #             })

            # Only generate PDF if we have valid question-answer pairs
            if question_response:
                # Prepare request data for PDF service

                report_data = {
                    "session_id": session_id,
                    "orgName": "Organization",  # Default name, can be made dynamic
                    "question_response": question_response,
                }
                # print(report_data)

                # Send request to PDF generation service
                async with httpx.AsyncClient() as client:
                    response = await client.post(
                        f"{REPORT_SERVICE_URL}/generate-pdf-report",
                        json=report_data,
                        timeout=30.0,
                    )
                    print(response)
                    if response.status_code == 200:
                        pdf_generated = True
                        pdf_content = response.content
                        print(
                            f"PDF report generated successfully for session {session_id}"
                        )
                    else:
                        print(f"Failed to generate PDF report: {response.status_code}")
                        pdf_content = None

        except Exception as pdf_error:
            print(f"Error generating PDF report: {pdf_error}")
            # Don't fail the entire operation if PDF generation fails

        # Remove from pending chats
        saved_count = len(chats_to_save)
        del pending_chats[session_id]

        # Encode PDF content as base64 if available
        pdf_base64 = None
        if pdf_content:
            pdf_base64 = base64.b64encode(pdf_content).decode("utf-8")

        return {
            "message": f"Successfully saved {saved_count} chats to database",
            "session_id": session_id,
            "saved_count": saved_count,
            "pdf_generated": pdf_generated,
            "pdf_content": pdf_base64,
        }

    except Exception as e:
        print(f"Error saving chats to database: {e}")
        raise HTTPException(
            status_code=500, detail="An internal error occurred while saving chats."
        )


@app.on_event("startup")
async def startup_event():
    """Test MongoDB connection on startup"""
    try:
        # Test connection
        await client.admin.command("ping")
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
            "timestamp": datetime.utcnow(),
        }

        # Add to pending chats
        if session_id not in pending_chats:
            pending_chats[session_id] = []

        pending_chats[session_id].append(chat_data)

        return {"message": "Chat added successfully", "session_id": session_id}

    except Exception as e:
        print(f"Error adding chat: {e}")
        raise HTTPException(status_code=500, detail="An internal error occurred.")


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
            "updated_at": doc.get("updated_at"),
        }

    except Exception as e:
        print(f"Error fetching chat history: {e}")
        raise HTTPException(status_code=500, detail="An internal error occurred.")


@app.get("/sessions")
async def get_all_sessions():
    """Get all chat sessions"""
    try:
        sessions = await collection.find(
            {}, {"session_id": 1, "created_at": 1, "updated_at": 1}
        ).to_list(length=None)
        return {"sessions": sessions}

    except Exception as e:
        print(f"Error fetching sessions: {e}")
        raise HTTPException(status_code=500, detail="An internal error occurred.")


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
        print(f"Error deleting session: {e}")
        raise HTTPException(status_code=500, detail="An internal error occurred.")


@app.get("/")
async def root():
    return {"message": "Chat Server is running!"}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=10000)
