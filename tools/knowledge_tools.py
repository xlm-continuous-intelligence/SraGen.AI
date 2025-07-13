#!/usr/bin/env python3
"""
MCP Server for SraGen.AI Knowledge Base
Provides access to questions and responses from MongoDB database with vector search capabilities
"""

import json
import logging
import os
from typing import Any, Dict, List, Optional

from fastmcp import FastMCP
from pymongo import MongoClient
from pymongo.errors import ConnectionFailure
from bson import ObjectId
import openai
import dotenv

from config import get_server_config, get_logging_config 

# Load environment variables
dotenv.load_dotenv()

# Configure logging
logging_config = get_logging_config()
logging.basicConfig(level=getattr(logging, logging_config['level']), format=logging_config['format'])
logger = logging.getLogger(__name__)

# MongoDB Atlas Configuration
MONGODB_CONFIG = {
    'connection_string': os.getenv('MONGODB_CONNECTION_STRING', None),
    'database_name': os.getenv('MONGODB_DATABASE_NAME', 'sragen_db'),
    'timeout': 30000
}

# Vector Search Configuration
VECTOR_CONFIG = {
    'model_name': 'text-embedding-3-small',
    'vector_dimension': 1536,
    'similarity_function': 'cosine'
}

class EmbeddingGenerator:
    def __init__(self, model_name: str = None, api_key: str = None):
        """Initialize embedding generator with OpenAI API"""
        self.model_name = model_name or VECTOR_CONFIG['model_name']
        self.api_key = api_key or os.getenv('OPENAI_API_KEY')
        self.client = None
        self.setup_client()
    
    def setup_client(self):
        """Setup OpenAI client"""
        try:
            if not self.api_key:
                raise ValueError("OpenAI API key not found. Please set OPENAI_API_KEY environment variable.")
            
            self.client = openai.OpenAI(api_key=self.api_key)
            logger.info(f"OpenAI client initialized with model: {self.model_name}")
        except Exception as e:
            logger.error(f"Error setting up OpenAI client: {e}")
            raise
    
    def generate_embedding(self, text: str) -> List[float]:
        """Generate embedding for given text using OpenAI API"""
        try:
            if not self.client:
                raise ValueError("OpenAI client not initialized")
            
            # Clean the text
            text = text.replace('\n', ' ').strip()
            if not text:
                return []
            
            # Generate embedding using OpenAI API
            response = self.client.embeddings.create(
                input=text,
                model=self.model_name
            )
            
            embedding = response.data[0].embedding
            return embedding
            
        except Exception as e:
            logger.error(f"Error generating embedding: {e}")
            return []

class DatabaseManager:
    """Manages MongoDB database connections and queries."""
    
    def __init__(self, config: Dict[str, Any] = None):
        self.connection_string = MONGODB_CONFIG['connection_string']
        self.database_name = MONGODB_CONFIG['database_name']
        self.timeout = MONGODB_CONFIG['timeout']
        self.client = None
        self.db = None
        self.embedding_generator = EmbeddingGenerator()
    
    def get_connection(self):
        """Get MongoDB database connection."""
        try:
            if self.client is None and self.connection_string:
                self.client = MongoClient(
                    self.connection_string,
                    serverSelectionTimeoutMS=self.timeout
                )
                # Test the connection
                self.client.admin.command('ping')
                self.db = self.client[self.database_name]
                logger.info(f"Connected to MongoDB database: {self.database_name}")
            return self.db
            
        except ConnectionFailure as e:
            logger.error(f"Error connecting to MongoDB: {e}")
            raise
    
    def close_connection(self):
        """Close database connection."""
        if self.client:
            self.client.close()
            self.client = None
            self.db = None
            logger.info("MongoDB connection closed")
    
    def get_questions(self, limit: Optional[int] = None, tag: Optional[str] = None) -> List[Dict]:
        """Get questions from the database."""
        try:
            db = self.get_connection()
            collection = db['questions']
            
            # Build query
            query = {}
            if tag:
                query['tag'] = tag
            
            # Execute query
            cursor = collection.find(query)
            if limit:
                cursor = cursor.limit(limit)
            
            questions = []
            for doc in cursor:
                questions.append({
                    'id': str(doc['_id']),
                    'question': doc.get('question', ''),
                    'tag': doc.get('tag', '')
                })
            
            return questions
        except Exception as e:
            logger.error(f"Error fetching questions: {e}")
            raise
    
    def get_question_by_id(self, question_id: str) -> Optional[Dict]:
        """Get a specific question by ID."""
        try:
            db = self.get_connection()
            collection = db['questions']
            
            doc = collection.find_one({'_id': ObjectId(question_id)})
            if doc:
                return {
                    'id': str(doc['_id']),
                    'question': doc.get('question', ''),
                    'tag': doc.get('tag', '')
                }
            return None
        except Exception as e:
            logger.error(f"Error fetching question by ID: {e}")
            raise
    
    def get_responses(self, question_id: Optional[str] = None, limit: Optional[int] = None) -> List[Dict]:
        """Get responses from the database."""
        try:
            db = self.get_connection()
            collection = db['responses']
            
            # Build query
            query = {}
            if question_id:
                query['question_id'] = ObjectId(question_id)
            
            # Execute query
            cursor = collection.find(query)
            if limit:
                cursor = cursor.limit(limit)
            
            responses = []
            for doc in cursor:
                responses.append({
                    'id': str(doc['_id']),
                    'question_id': str(doc.get('question_id', '')),
                    'response': doc.get('response', ''),
                    'rating': doc.get('rating', 0)
                })
            
            return responses
        except Exception as e:
            logger.error(f"Error fetching responses: {e}")
            raise
    
    def get_response_by_id(self, response_id: str) -> Optional[Dict]:
        """Get a specific response by ID."""
        try:
            db = self.get_connection()
            collection = db['responses']
            
            doc = collection.find_one({'_id': ObjectId(response_id)})
            if doc:
                return {
                    'id': str(doc['_id']),
                    'question_id': str(doc.get('question_id', '')),
                    'response': doc.get('response', ''),
                    'rating': doc.get('rating', 0)
                }
            return None
        except Exception as e:
            logger.error(f"Error fetching response by ID: {e}")
            raise
    
    def get_questions_with_responses(self, limit: Optional[int] = None) -> List[Dict]:
        """Get questions with their associated responses."""
        try:
            db = self.get_connection()
            questions_collection = db['questions']
            responses_collection = db['responses']
            
            # Aggregation pipeline to join questions with responses
            pipeline = [
                {
                    '$lookup': {
                        'from': 'responses',
                        'localField': '_id',
                        'foreignField': 'question_id',
                        'as': 'responses'
                    }
                },
                {
                    '$project': {
                        'id': {'$toString': '$_id'},
                        'question': 1,
                        'tag': 1,
                        'responses': {
                            '$map': {
                                'input': '$responses',
                                'as': 'response',
                                'in': {
                                    'id': {'$toString': '$$response._id'},
                                    'response': '$$response.response',
                                    'rating': '$$response.rating'
                                }
                            }
                        }
                    }
                }
            ]
            
            if limit:
                pipeline.append({'$limit': limit})
            
            questions_with_responses = list(questions_collection.aggregate(pipeline))
            return questions_with_responses
        except Exception as e:
            logger.error(f"Error fetching questions with responses: {e}")
            raise
    
    def get_database_stats(self) -> Dict:
        """Get database statistics."""
        try:
            db = self.get_connection()
            
            # Get question count
            question_count = db['questions'].count_documents({})
            
            # Get response count
            response_count = db['responses'].count_documents({})
            
            # Get average rating
            avg_rating_pipeline = [
                {'$match': {'rating': {'$ne': None}}},
                {'$group': {'_id': None, 'avg_rating': {'$avg': '$rating'}}}
            ]
            avg_rating_result = list(db['responses'].aggregate(avg_rating_pipeline))
            avg_rating = avg_rating_result[0]['avg_rating'] if avg_rating_result else 0
            
            # Get unique tags
            unique_tags = db['questions'].distinct('tag')
            
            return {
                'total_questions': question_count,
                'total_responses': response_count,
                'average_rating': round(float(avg_rating), 2) if avg_rating else 0,
                'unique_tags': unique_tags
            }
        except Exception as e:
            logger.error(f"Error fetching database stats: {e}")
            raise
    
    def vector_search_questions(self, query_text: str, limit: int = 10) -> List[Dict]:
        """Perform vector search on questions collection."""
        try:
            # Generate embedding for query
            query_embedding = self.embedding_generator.generate_embedding(query_text)
            
            if not query_embedding:
                logger.error("Failed to generate query embedding")
                return []
            
            db = self.get_connection()
            collection = db['questions']
            
            # Vector search pipeline
            pipeline = [
                {
                    "$vectorSearch": {
                        "index": "questions_vector_index",
                        "path": "question_embedding",
                        "queryVector": query_embedding,
                        "numCandidates": 100,
                        "limit": limit
                    }
                },
                {
                    "$project": {
                        "id": {"$toString": "$_id"},
                        "question": 1,
                        "tag": 1,
                        "score": {"$meta": "vectorSearchScore"}
                    }
                }
            ]
            
            results = list(collection.aggregate(pipeline))
            logger.info(f"Vector search returned {len(results)} questions")
            return results
            
        except Exception as e:
            logger.error(f"Error performing vector search on questions: {e}")
            return []
    
    def vector_search_responses(self, query_text: str, limit: int = 10) -> List[Dict]:
        """Perform vector search on responses collection."""
        try:
            # Generate embedding for query
            query_embedding = self.embedding_generator.generate_embedding(query_text)
            
            if not query_embedding:
                logger.error("Failed to generate query embedding")
                return []
            
            db = self.get_connection()
            collection = db['responses']
            
            # Vector search pipeline
            pipeline = [
                {
                    "$vectorSearch": {
                        "index": "responses_vector_index",
                        "path": "response_embedding",
                        "queryVector": query_embedding,
                        "numCandidates": 100,
                        "limit": limit
                    }
                },
                {
                    "$project": {
                        "id": {"$toString": "$_id"},
                        "question_id": {"$toString": "$question_id"},
                        "response": 1,
                        "rating": 1,
                        "score": {"$meta": "vectorSearchScore"}
                    }
                }
            ]
            
            results = list(collection.aggregate(pipeline))
            logger.info(f"Vector search returned {len(results)} responses")
            return results
            
        except Exception as e:
            logger.error(f"Error performing vector search on responses: {e}")
            return []

# Initialize database manager
db_manager = DatabaseManager()

# Initialize FastMCP server
server_config = get_server_config()
mcp = FastMCP(server_config["name"])

# Resources
@mcp.resource("questions://all")
async def get_all_questions() -> str:
    """Get all questions in the knowledge base."""
    try:
        questions = db_manager.get_questions()
        return json.dumps(questions, indent=2)
    except Exception as e:
        logger.error(f"Error getting all questions: {e}")
        return f"Error: {str(e)}"

@mcp.resource("responses://all")
async def get_all_responses() -> str:
    """Get all responses in the knowledge base."""
    try:
        responses = db_manager.get_responses()
        return json.dumps(responses, indent=2)
    except Exception as e:
        logger.error(f"Error getting all responses: {e}")
        return f"Error: {str(e)}"

@mcp.resource("questions-with-responses://all")
async def get_questions_with_responses_resource() -> str:
    """Get questions with their associated responses."""
    try:
        questions_with_responses = db_manager.get_questions_with_responses()
        return json.dumps(questions_with_responses, indent=2)
    except Exception as e:
        logger.error(f"Error getting questions with responses: {e}")
        return f"Error: {str(e)}"

@mcp.resource("stats://database")
async def get_database_stats_resource() -> str:
    """Get database statistics."""
    try:
        stats = db_manager.get_database_stats()
        return json.dumps(stats, indent=2)
    except Exception as e:
        logger.error(f"Error getting database stats: {e}")
        return f"Error: {str(e)}"

# Tools
@mcp.tool()
async def get_questions(limit: Optional[int] = None, tag: Optional[str] = None) -> str:
    """Get questions from the database.
    
    Args:
        limit: Maximum number of questions to return
        tag: Filter questions by tag
    """
    try:
        questions = db_manager.get_questions(limit=limit, tag=tag)
        return json.dumps(questions, indent=2)
    except Exception as e:
        logger.error(f"Error getting questions: {e}")
        return f"Error: {str(e)}"

@mcp.tool()
async def get_question_by_id(question_id: str) -> str:
    """Get a specific question by ID.
    
    Args:
        question_id: ID of the question to retrieve
    """
    try:
        question = db_manager.get_question_by_id(question_id)
        if question:
            return json.dumps(question, indent=2)
        else:
            return "Question not found"
    except Exception as e:
        logger.error(f"Error getting question by ID: {e}")
        return f"Error: {str(e)}"

@mcp.tool()
async def get_responses(question_id: Optional[str] = None, limit: Optional[int] = None) -> str:
    """Get responses from the database.
    
    Args:
        question_id: Filter responses by question ID
        limit: Maximum number of responses to return
    """
    try:
        responses = db_manager.get_responses(question_id=question_id, limit=limit)
        return json.dumps(responses, indent=2)
    except Exception as e:
        logger.error(f"Error getting responses: {e}")
        return f"Error: {str(e)}"

@mcp.tool()
async def get_response_by_id(response_id: str) -> str:
    """Get a specific response by ID.
    
    Args:
        response_id: ID of the response to retrieve
    """
    try:
        response = db_manager.get_response_by_id(response_id)
        if response:
            return json.dumps(response, indent=2)
        else:
            return "Response not found"
    except Exception as e:
        logger.error(f"Error getting response by ID: {e}")
        return f"Error: {str(e)}"

@mcp.tool()
async def get_questions_with_responses(limit: Optional[int] = None) -> str:
    """Get questions with their associated responses.
    
    Args:
        limit: Maximum number of questions to return
    """
    try:
        questions_with_responses = db_manager.get_questions_with_responses(limit=limit)
        return json.dumps(questions_with_responses, indent=2)
    except Exception as e:
        logger.error(f"Error getting questions with responses: {e}")
        return f"Error: {str(e)}"

@mcp.tool()
async def get_database_stats() -> str:
    """Get database statistics."""
    try:
        stats = db_manager.get_database_stats()
        return json.dumps(stats, indent=2)
    except Exception as e:
        logger.error(f"Error getting database stats: {e}")
        return f"Error: {str(e)}"

@mcp.tool()
async def semantic_search_questions(query: str, limit: Optional[int] = 10) -> str:
    """Perform semantic search on questions using vector similarity.
    
    Args:
        query: Search query text
        limit: Maximum number of results to return (default: 10)
    """
    try:
        results = db_manager.vector_search_questions(query, limit=limit or 10)
        return json.dumps(results, indent=2)
    except Exception as e:
        logger.error(f"Error performing semantic search on questions: {e}")
        return f"Error: {str(e)}"

@mcp.tool()
async def semantic_search_responses(query: str, limit: Optional[int] = 10) -> str:
    """Perform semantic search on responses using vector similarity.
    
    Args:
        query: Search query text
        limit: Maximum number of results to return (default: 10)
    """
    try:
        results = db_manager.vector_search_responses(query, limit=limit or 10)
        return json.dumps(results, indent=2)
    except Exception as e:
        logger.error(f"Error performing semantic search on responses: {e}")
        return f"Error: {str(e)}"

@mcp.tool()
async def semantic_search_combined(query: str, limit: Optional[int] = 10) -> str:
    """Perform semantic search on both questions and responses, returning combined results.
    
    Args:
        query: Search query text
        limit: Maximum number of results to return per collection (default: 10)
    """
    try:
        questions_results = db_manager.vector_search_questions(query, limit=limit or 10)
        responses_results = db_manager.vector_search_responses(query, limit=limit or 10)
        
        combined_results = {
            'questions': questions_results,
            'responses': responses_results,
            'total_results': len(questions_results) + len(responses_results)
        }
        
        return json.dumps(combined_results, indent=2)
    except Exception as e:
        logger.error(f"Error performing combined semantic search: {e}")
        return f"Error: {str(e)}"
    
def main():
    """Main function to run the MCP server."""
    # Initialize database connection
    try:
        logger.info("Initializing MongoDB connection...")
        db_manager.get_connection()
        logger.info("MongoDB connection established successfully")
    except Exception as e:
        logger.error(f"Failed to connect to MongoDB: {e}")
        logger.error("Please ensure MongoDB Atlas is accessible and connection string is correct")
        return
    
    # Run the FastMCP server with stdio transport (for Claude Desktop)
    logger.info("Starting FastMCP server...")
    mcp.run(transport="http", host="127.0.0.1", port=9000)

if __name__ == "__main__":
    main()