# Chat Server with MongoDB

A simple FastAPI server that stores chat conversations in MongoDB Atlas with manual save functionality.

## Features

- **Simple Chat Storage**: Stores chats in MongoDB with session-based organization
- **Manual Save**: Save pending chats to database when needed via API call
- **In-Memory Buffer**: Keeps recent chats in memory for immediate access
- **MongoDB Atlas Support**: Uses MongoDB Atlas connection string

## Setup

1. **Install Dependencies**:
   ```bash
   pip install fastapi uvicorn motor pymongo
   ```

2. **Environment Variables**:
   ```bash
   export MONGO_CONNECTION_STRING="mongodb+srv://username:password@cluster.mongodb.net/"
   export DATABASE_NAME="chat_db"
   ```

   Or create a `.env` file:
   ```
   MONGO_CONNECTION_STRING=mongodb+srv://username:password@cluster.mongodb.net/
   DATABASE_NAME=chat_db
   ```

3. **Run the Server**:
   ```bash
   python server.py
   ```

   The server will start on `http://localhost:8000`

## API Endpoints

### 1. Add Chat Message
```http
POST /chat
Content-Type: application/json

{
    "session_id": "unique-session-id",
    "chat": {
        "type": "question",  // or "answer"
        "message": "Your message here"
    }
}
```

### 2. Save Chat Session
```http
POST /chat/{session_id}/save
```

Response:
```json
{
    "message": "Successfully saved 2 chats to database",
    "session_id": "unique-session-id",
    "saved_count": 2
}
```

### 3. Get Chat History
```http
GET /chat/{session_id}
```

Response:
```json
{
    "session_id": "unique-session-id",
    "chats": [
        {
            "type": "question",
            "message": "What is the capital of France?",
            "timestamp": "2024-01-01T12:00:00"
        },
        {
            "type": "answer",
            "message": "The capital of France is Paris.",
            "timestamp": "2024-01-01T12:00:01"
        }
    ],
    "created_at": "2024-01-01T12:00:00",
    "updated_at": "2024-01-01T12:00:01"
}
```

### 4. Get All Sessions
```http
GET /sessions
```

### 5. Delete Chat Session
```http
DELETE /chat/{session_id}
```

### 6. Server Status
```http
GET /
```

## Document Structure

The MongoDB documents are stored in the `chats` collection with the following structure:

```json
{
    "_id": "ObjectId",
    "session_id": "unique-session-id",
    "chats": [
        {
            "type": "question",
            "message": "What is the capital of France?",
            "timestamp": "2024-01-01T12:00:00.000Z"
        },
        {
            "type": "answer", 
            "message": "The capital of France is Paris.",
            "timestamp": "2024-01-01T12:00:01.000Z"
        }
    ],
    "created_at": "2024-01-01T12:00:00.000Z",
    "updated_at": "2024-01-01T12:00:01.000Z"
}
```

## How It Works

1. **Immediate Storage**: New chat messages are immediately stored in memory
2. **Manual Save**: Call the `/chat/{session_id}/save` endpoint to save pending chats to MongoDB
3. **Seamless Access**: When you request chat history, you get both saved and pending chats
4. **Efficient Updates**: Existing sessions are updated with new chats, new sessions create new documents

## Testing

Run the example usage script:
```bash
python example_usage.py
```

This will:
- Create a new chat session
- Add a question and answer
- Show immediate chat history (from memory)
- Manually save chats to database
- Show updated chat history (from database)

## Interactive API Documentation

Visit `http://localhost:8000/docs` for interactive API documentation powered by FastAPI's automatic OpenAPI generation. 