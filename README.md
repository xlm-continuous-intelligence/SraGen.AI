# SraGen.AI Platform

A comprehensive AI agent platform for auditing and validation workflows. Originally developed for the GenAI.Works hackathon.

## 🏗️ Architecture Overview

SraGen.AI consists of multiple services that work together to provide a complete audit and validation platform:

### Core Services

1. **Main Application** - Docker Compose orchestrated services
2. **Validator Server** - Port 10011 (`validator_server.py`)
3. **Auditor Server** - Port 10010 (`auditor_server.py`)
4. **Backend Chat Server** - Port 10000 (`backend/server.py`)
5. **Report Generation Service** - Port 10001 (`ReportGeneration/app.py`)
6. **MCP Server** - Knowledge base tools (`tools/knowledge_tools.py`)
7. **Document Analyzer Agent** - AI agent for document analysis

## 🚀 Quick Start

### Prerequisites

- [Docker](https://docs.docker.com/get-docker/) and [Docker Compose](https://docs.docker.com/compose/install/)
- Python 3.12+
- MongoDB Atlas account
- OpenAI API key

### Environment Setup

1. **Clone the repository**:
   ```bash
   git clone <repository-url>
   ```

2. **Create `.env` file** in the root directory:
   ```bash
   # AI Services
   OPENAI_API_KEY=your_openai_api_key_here
   
   # MongoDB Atlas Configuration
   MONGODB_CONNECTION_STRING=mongodb+srv://username:password@cluster.mongodb.net/
   MONGODB_DATABASE_NAME=DATABASE_NAME
   ```

3. **Start the main application**:
   ```bash
   docker-compose up
   ```

4. **Start additional servers** (in separate terminals):
   ```bash
   # Validator Server (Port 10011)
   uv run validator_server.py
   
   # Auditor Server (Port 10010)
   uv run auditor_server.py
   
   # Backend Chat Server (Port 10000)
   cd backend && uv run server.py
   
   # Report Generation Service (Port 10001)
   cd ReportGeneration && uv run app.py
   
   # MCP Server (Knowledge Tools)
   cd tools && uv run knowledge_tools.py
   
   # Document Analyzer Agent
   cd genai_agents_example/document_analyzer_agent && uv run main.py
   ```

### Service Endpoints

- **Main Application**: Check `docker-compose.yml` for exposed ports
- **Validator Server**: http://localhost:10011
- **Auditor Server**: http://localhost:10010
- **Backend Chat Server**: http://localhost:10000
- **Report Generation**: http://localhost:10001
- **Agent Cards**: 
  - Validator: http://localhost:10011/.well-known/agent.json
  - Auditor: http://localhost:10010/.well-known/agent.json

## 🔧 Service Configuration

### Validator & Auditor Servers

Both servers use the same configuration structure with different ports:

```python
AGENT_CONFIG = {
    "auditor": {
        "class": AuditorAgent,
        "port": 10010,
        "card_path": "agent_cards/auditor_agent.json",
    },
    "validator": {
        "class": ValidatorAgent,
        "port": 10011,
        "card_path": "agent_cards/validator_agent.json",
    },
}
```


### Backend Chat Server

The backend server handles chat sessions and integrates with MongoDB:

- **Port**: 10000
- **Database**: MongoDB Atlas
- **Features**: Chat history, session management, PDF report generation

**Key endpoints**:
- `POST /chat` - Add chat message
- `GET /chat/{session_id}` - Get chat history
- `POST /chat/{session_id}/save` - Save session to database
- `GET /sessions` - Get all sessions
- `DELETE /chat/{session_id}` - Delete session

### Report Generation Service

PDF report generation service for audit results:

- **Port**: 10001
- **File**: `ReportGeneration/app.py`

**Key endpoints**:
- `POST /generate-pdf-report` - Generate PDF report
- `GET /health` - Health check

### MCP Server (Knowledge Tools)

MongoDB-based knowledge base with vector search capabilities:

- **File**: `tools/knowledge_tools.py`
- **Database**: MongoDB Atlas with vector search
- **Features**: Question/answer retrieval, semantic search, embeddings

**Available tools**:
- `get_all_questions()` - Retrieve all questions
- `get_responses()` - Get responses by question ID
- `vector_search_questions()` - Semantic search on questions
- `vector_search_responses()` - Semantic search on responses
- `semantic_search_combined()` - Combined semantic search

### Document Analyzer Agent

AI agent for analyzing document content:

- **File**: `genai_agents_example/document_analyzer_agent/main.py`
- **Features**: PDF text extraction, content analysis, keyword extraction

**Analysis types**:
- `summary` - Document summary
- `keywords` - Keyword extraction
- `word_count` - Word count analysis
- `insights` - Content insights

## 📦 Dependencies

### Main Dependencies (from `pyproject.toml`)

```toml
requires-python = ">=3.13"
dependencies = [
    "a2a>=0.44",
    "a2a-sdk[mysql]>=0.2.11",
    "fastapi>=0.116.1",
    "fastmcp>=2.10.5",
    "langchain>=0.3.26",
    "langchain-mcp-adapters>=0.1.9",
    "langchain-openai>=0.3.27",
    "langgraph>=0.5.2",
    "motor>=3.7.1",
    "openai>=1.95.1",
    "pymongo>=4.13.2",
    "uvicorn>=0.34.0",
    "pypdf>=4.0.0",
    "genai-protocol"
]
```