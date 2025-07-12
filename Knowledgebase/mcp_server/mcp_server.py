#!/usr/bin/env python3
"""
MCP Server for SraGen.AI Knowledge Base
Provides access to questions and responses from SQLite database
"""

import asyncio
import json
import logging
import sqlite3
from typing import Any, Dict, List, Optional, Sequence

from fastmcp import FastMCP

from config import get_database_config, get_server_config, get_logging_config

# Configure logging
logging_config = get_logging_config()
logging.basicConfig(level=getattr(logging, logging_config['level']), format=logging_config['format'])
logger = logging.getLogger(__name__)

class DatabaseManager:
    """Manages SQLite database connections and queries."""
    
    def __init__(self, config: Dict[str, Any]):
        self.database_path = config["database_path"]
        self.connection = None
    
    def get_connection(self):
        """Get SQLite database connection."""
        try:
            if self.connection is None:
                self.connection = sqlite3.connect(self.database_path, check_same_thread=False)
                self.connection.row_factory = sqlite3.Row  # Enable dict-like access
            return self.connection
        except sqlite3.Error as e:
            logger.error(f"Error connecting to SQLite: {e}")
            raise
    
    def close_connection(self):
        """Close database connection."""
        if self.connection:
            self.connection.close()
            self.connection = None
    
    def get_questions(self, limit: Optional[int] = None, tag: Optional[str] = None) -> List[Dict]:
        """Get questions from the database."""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            query = "SELECT id, question, tag FROM questions"
            params = []
            
            if tag:
                query += " WHERE tag = ?"
                params.append(tag)
            
            if limit:
                query += " LIMIT ?"
                params.append(limit)
            
            cursor.execute(query, params)
            questions = [dict(row) for row in cursor.fetchall()]
            cursor.close()
            
            return questions
        except sqlite3.Error as e:
            logger.error(f"Error fetching questions: {e}")
            raise
    
    def get_question_by_id(self, question_id: int) -> Optional[Dict]:
        """Get a specific question by ID."""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            cursor.execute("SELECT id, question, tag FROM questions WHERE id = ?", (question_id,))
            result = cursor.fetchone()
            cursor.close()
            
            return dict(result) if result else None
        except sqlite3.Error as e:
            logger.error(f"Error fetching question by ID: {e}")
            raise
    
    def get_responses(self, question_id: Optional[int] = None, limit: Optional[int] = None) -> List[Dict]:
        """Get responses from the database."""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            query = "SELECT id, question_id, response, rating FROM responses"
            params = []
            
            if question_id:
                query += " WHERE question_id = ?"
                params.append(question_id)
            
            if limit:
                query += " LIMIT ?"
                params.append(limit)
            
            cursor.execute(query, params)
            responses = [dict(row) for row in cursor.fetchall()]
            cursor.close()
            
            return responses
        except sqlite3.Error as e:
            logger.error(f"Error fetching responses: {e}")
            raise
    
    def get_response_by_id(self, response_id: int) -> Optional[Dict]:
        """Get a specific response by ID."""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            cursor.execute("SELECT id, question_id, response, rating FROM responses WHERE id = ?", (response_id,))
            result = cursor.fetchone()
            cursor.close()
            
            return dict(result) if result else None
        except sqlite3.Error as e:
            logger.error(f"Error fetching response by ID: {e}")
            raise
    
    def get_questions_with_responses(self, limit: Optional[int] = None) -> List[Dict]:
        """Get questions with their associated responses."""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            query = """
                SELECT 
                    q.id as question_id,
                    q.question,
                    q.tag,
                    r.id as response_id,
                    r.response,
                    r.rating
                FROM questions q
                LEFT JOIN responses r ON q.id = r.question_id
                ORDER BY q.id, r.id
            """
            
            if limit:
                query += f" LIMIT {limit}"
            
            cursor.execute(query)
            results = [dict(row) for row in cursor.fetchall()]
            cursor.close()
            
            # Group responses by question
            questions_dict = {}
            for row in results:
                question_id = row['question_id']
                
                if question_id not in questions_dict:
                    questions_dict[question_id] = {
                        'id': question_id,
                        'question': row['question'],
                        'tag': row['tag'],
                        'responses': []
                    }
                
                if row['response_id']:
                    questions_dict[question_id]['responses'].append({
                        'id': row['response_id'],
                        'response': row['response'],
                        'rating': row['rating']
                    })
            
            return list(questions_dict.values())
        except sqlite3.Error as e:
            logger.error(f"Error fetching questions with responses: {e}")
            raise
    
    def get_database_stats(self) -> Dict:
        """Get database statistics."""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            # Get question count
            cursor.execute("SELECT COUNT(*) as count FROM questions")
            question_count = cursor.fetchone()['count']
            
            # Get response count
            cursor.execute("SELECT COUNT(*) as count FROM responses")
            response_count = cursor.fetchone()['count']
            
            # Get average rating
            cursor.execute("SELECT AVG(rating) as avg_rating FROM responses WHERE rating IS NOT NULL")
            avg_rating = cursor.fetchone()['avg_rating']
            
            # Get unique tags
            cursor.execute("SELECT DISTINCT tag FROM questions")
            tags = [row['tag'] for row in cursor.fetchall()]
            
            cursor.close()
            
            return {
                'total_questions': question_count,
                'total_responses': response_count,
                'average_rating': round(float(avg_rating), 2) if avg_rating else 0,
                'unique_tags': tags
            }
        except sqlite3.Error as e:
            logger.error(f"Error fetching database stats: {e}")
            raise

# Initialize database manager
db_config = get_database_config()
db_manager = DatabaseManager(db_config)

# Initialize FastMCP server
server_config = get_server_config()
mcp = FastMCP(server_config["name"], )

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
async def get_question_by_id(question_id: int) -> str:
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
async def get_responses(question_id: Optional[int] = None, limit: Optional[int] = None) -> str:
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
async def get_response_by_id(response_id: int) -> str:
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
    
def main():
    """Main function to run the MCP server."""
    # Initialize database connection
    try:
        logger.info("Initializing database connection...")
        db_manager.get_connection()
        logger.info("Database connection established successfully")
    except Exception as e:
        logger.error(f"Failed to connect to database: {e}")
        logger.error("Please ensure the SQLite database exists and is accessible")
        return
    
    # Run the FastMCP server with stdio transport (for Claude Desktop)
    logger.info("Starting FastMCP server...")
    mcp.run(transport="http", host="127.0.0.1", port=9000)

if __name__ == "__main__":
    main()