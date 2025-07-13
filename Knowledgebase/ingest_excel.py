import pandas as pd
import logging
from typing import Optional, List, Dict, Any
import os
import numpy as np
from pymongo import MongoClient, TEXT
from pymongo.errors import ConnectionFailure, DuplicateKeyError
from bson import ObjectId
import openai
# from sentence_transformers import SentenceTransformer
import json
import dotenv

dotenv.load_dotenv()

# MongoDB Atlas Configuration
DATABASE_CONFIG = {
    'connection_string': os.environ.get('MONGODB_CONNECTION_STRING'),
    'database_name': os.environ.get('MONGODB_DATABASE_NAME'),
    'timeout': 30000  # Connection timeout in milliseconds
}

# Vector Search Configuration
VECTOR_CONFIG = {
    'model_name': 'text-embedding-3-small',  # OpenAI embedding model
    'vector_dimension': 1536,  # Dimension for text-embedding-3-small
    'similarity_function': 'cosine'
}

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class EmbeddingGenerator:
    def __init__(self, model_name: str = None, api_key: str = None):
        """
        Initialize embedding generator with OpenAI API
        """
        self.model_name = model_name or VECTOR_CONFIG['model_name']
        self.api_key = api_key or os.getenv('OPENAI_API_KEY')
        self.client = None
        self.setup_client()
    
    def setup_client(self):
        """
        Setup OpenAI client
        """
        try:
            if not self.api_key:
                raise ValueError("OpenAI API key not found. Please set OPENAI_API_KEY environment variable.")
            
            self.client = openai.OpenAI(api_key=self.api_key)
            logger.info(f"OpenAI client initialized with model: {self.model_name}")
        except Exception as e:
            logger.error(f"Error setting up OpenAI client: {e}")
            raise
    
    def generate_embedding(self, text: str) -> List[float]:
        """
        Generate embedding for given text using OpenAI API
        """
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
    
    def generate_embeddings_batch(self, texts: List[str]) -> List[List[float]]:
        """
        Generate embeddings for batch of texts using OpenAI API
        """
        try:
            if not self.client:
                raise ValueError("OpenAI client not initialized")
            
            # Clean the texts
            cleaned_texts = []
            for text in texts:
                cleaned_text = text.replace('\n', ' ').strip()
                if cleaned_text:
                    cleaned_texts.append(cleaned_text)
                else:
                    cleaned_texts.append(" ")  # Placeholder for empty text
            
            # OpenAI API supports batch requests up to 2048 inputs
            batch_size = 100  # Conservative batch size
            all_embeddings = []
            
            for i in range(0, len(cleaned_texts), batch_size):
                batch = cleaned_texts[i:i + batch_size]
                
                logger.info(f"Processing batch {i//batch_size + 1}/{(len(cleaned_texts) + batch_size - 1)//batch_size}")
                
                response = self.client.embeddings.create(
                    input=batch,
                    model=self.model_name
                )
                
                batch_embeddings = [item.embedding for item in response.data]
                all_embeddings.extend(batch_embeddings)
            
            return all_embeddings
            
        except Exception as e:
            logger.error(f"Error generating batch embeddings: {e}")
            return []

class DatabaseManager:
    def __init__(self, connection_string: str = None, database_name: str = None):
        """
        Initialize database connection parameters for MongoDB Atlas
        """
        self.connection_string = connection_string or DATABASE_CONFIG['connection_string']
        self.database_name = database_name or DATABASE_CONFIG['database_name']
        self.timeout = DATABASE_CONFIG['timeout']
        self.client = None
        self.db = None
        self.embedding_generator = EmbeddingGenerator()
        
    def connect(self) -> bool:
        """
        Establish connection to MongoDB Atlas
        """
        try:
            # Connect to MongoDB Atlas
            self.client = MongoClient(
                self.connection_string,
                serverSelectionTimeoutMS=self.timeout
            )
            
            # Test the connection
            self.client.admin.command('ping')
            
            # Get database
            self.db = self.client[self.database_name]
            
            logger.info(f"Successfully connected to MongoDB Atlas database: {self.database_name}")
            return True
            
        except ConnectionFailure as e:
            logger.error(f"Error connecting to MongoDB Atlas: {e}")
            return False
        except Exception as e:
            logger.error(f"Unexpected error connecting to MongoDB Atlas: {e}")
            return False
    
    def create_collections_and_indexes(self) -> bool:
        """
        Create collections and vector search indexes for questions and responses
        Note: Vector search indexes in MongoDB Atlas are typically created through the Atlas UI
        or using the Atlas Administration API. This method provides the configuration.
        """
        try:
            # Get collections (they'll be created automatically when we insert data)
            questions_collection = self.db['questions']
            responses_collection = self.db['responses']
            
            # Create regular indexes for non-vector fields
            try:
                questions_collection.create_index([("question", 1)], name="question_index")
                logger.info("Created index on questions.question field")
            except DuplicateKeyError:
                logger.info("Index on questions.question already exists")
            
            try:
                responses_collection.create_index([("question_id", 1)], name="question_id_index")
                logger.info("Created index on responses.question_id field")
            except DuplicateKeyError:
                logger.info("Index on responses.question_id already exists")
            
            # Log vector search index configurations
            # These need to be created manually in Atlas UI or via Admin API
            logger.info("=== VECTOR SEARCH INDEX CONFIGURATIONS ===")
            logger.info("Please create the following vector search indexes in MongoDB Atlas:")
            
            questions_vector_index = {
                "name": "questions_vector_index",
                "type": "vectorSearch",
                "definition": {
                    "fields": [
                        {
                            "type": "vector",
                            "path": "question_embedding",
                            "numDimensions": VECTOR_CONFIG['vector_dimension'],
                            "similarity": VECTOR_CONFIG['similarity_function']
                        }
                    ]
                }
            }
            
            responses_vector_index = {
                "name": "responses_vector_index", 
                "type": "vectorSearch",
                "definition": {
                    "fields": [
                        {
                            "type": "vector",
                            "path": "response_embedding",
                            "numDimensions": VECTOR_CONFIG['vector_dimension'],
                            "similarity": VECTOR_CONFIG['similarity_function']
                        }
                    ]
                }
            }
            
            logger.info(f"Questions Vector Index Config: {json.dumps(questions_vector_index, indent=2)}")
            logger.info(f"Responses Vector Index Config: {json.dumps(responses_vector_index, indent=2)}")
            
            logger.info("Collections and indexes created successfully")
            return True
            
        except Exception as e:
            logger.error(f"Error creating collections and indexes: {e}")
            return False
    
    def insert_questions(self, questions_data: List[Dict[str, Any]]) -> bool:
        """
        Insert questions data with vector embeddings into the questions collection
        """
        try:
            if not questions_data:
                logger.warning("No questions data to insert")
                return True
            
            # Get questions collection
            questions_collection = self.db['questions']
            
            # Prepare documents for insert with embeddings
            documents = []
            questions_text = [q.get('question', '') for q in questions_data]
            
            # Generate embeddings for all questions
            logger.info(f"Generating embeddings for {len(questions_text)} questions...")
            embeddings = self.embedding_generator.generate_embeddings_batch(questions_text)
            
            for i, question_data in enumerate(questions_data):
                doc = {
                    'question': question_data.get('question', ''),
                    'tag': question_data.get('tag', ''),
                    'question_embedding': embeddings[i] if i < len(embeddings) else []
                }
                documents.append(doc)
            
            # Insert documents
            result = questions_collection.insert_many(documents)
            logger.info(f"Inserted {len(result.inserted_ids)} questions with embeddings successfully")
            
            return True
            
        except Exception as e:
            logger.error(f"Error inserting questions: {e}")
            return False
    
    def insert_responses(self, responses_data: List[Dict[str, Any]]) -> bool:
        """
        Insert responses data with vector embeddings into the responses collection
        """
        try:
            if not responses_data:
                logger.warning("No responses data to insert")
                return True
            
            # Get responses collection
            responses_collection = self.db['responses']
            
            # Prepare documents for insert with embeddings
            documents = []
            responses_text = [r.get('response', '') for r in responses_data]
            
            # Generate embeddings for all responses
            logger.info(f"Generating embeddings for {len(responses_text)} responses...")
            embeddings = self.embedding_generator.generate_embeddings_batch(responses_text)
            
            for i, response_data in enumerate(responses_data):
                doc = {
                    'question_id': response_data.get('question_id'),
                    'response': response_data.get('response', ''),
                    'rating': response_data.get('rating', 0),
                    'response_embedding': embeddings[i] if i < len(embeddings) else []
                }
                documents.append(doc)
            
            # Insert documents
            result = responses_collection.insert_many(documents)
            logger.info(f"Inserted {len(result.inserted_ids)} responses with embeddings successfully")
            
            return True
            
        except Exception as e:
            logger.error(f"Error inserting responses: {e}")
            return False
    
    def vector_search_questions(self, query_text: str, limit: int = 10) -> List[Dict[str, Any]]:
        """
        Perform vector search on questions collection
        """
        try:
            # Generate embedding for query
            query_embedding = self.embedding_generator.generate_embedding(query_text)
            
            if not query_embedding:
                logger.error("Failed to generate query embedding")
                return []
            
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
                        "question": 1,
                        "tag": 1,
                        "score": {"$meta": "vectorSearchScore"}
                    }
                }
            ]
            
            questions_collection = self.db['questions']
            results = list(questions_collection.aggregate(pipeline))
            
            logger.info(f"Vector search returned {len(results)} questions")
            return results
            
        except Exception as e:
            logger.error(f"Error performing vector search on questions: {e}")
            return []
    
    def vector_search_responses(self, query_text: str, limit: int = 10) -> List[Dict[str, Any]]:
        """
        Perform vector search on responses collection
        """
        try:
            # Generate embedding for query
            query_embedding = self.embedding_generator.generate_embedding(query_text)
            
            if not query_embedding:
                logger.error("Failed to generate query embedding")
                return []
            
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
                        "question_id": 1,
                        "response": 1,
                        "rating": 1,
                        "score": {"$meta": "vectorSearchScore"}
                    }
                }
            ]
            
            responses_collection = self.db['responses']
            results = list(responses_collection.aggregate(pipeline))
            
            logger.info(f"Vector search returned {len(results)} responses")
            return results
            
        except Exception as e:
            logger.error(f"Error performing vector search on responses: {e}")
            return []
    
    def get_question_id_by_text(self, question_text: str) -> Optional[ObjectId]:
        """
        Get question ID by question text
        """
        try:
            # Get questions collection
            questions_collection = self.db['questions']
            
            # Find question by text
            result = questions_collection.find_one({"question": question_text})
            return result['_id'] if result else None
            
        except Exception as e:
            logger.error(f"Error getting question ID: {e}")
            return None
    
    def close_connection(self):
        """
        Close database connection
        """
        if self.client:
            self.client.close()
            logger.info("MongoDB Atlas connection closed")

class ExcelDataProcessor:
    def __init__(self, excel_file_path: str):
        """
        Initialize with path to Excel file
        """
        
        # Handle file path - if it's just a filename and file exists in current directory, use it directly
        if os.path.exists(excel_file_path):
            self.excel_file_path = excel_file_path
        elif not excel_file_path.startswith("Knowledgebase") and os.path.exists(f"Knowledgebase/{excel_file_path}"):
            self.excel_file_path = f"Knowledgebase/{excel_file_path}"
        else:
            self.excel_file_path = excel_file_path
        
        self.df = None
    
    def load_excel_data(self) -> bool:
        """
        Load data from Excel file
        """
        try:
            # Try to read the Excel file
            self.df = pd.read_excel(self.excel_file_path)
            logger.info(f"Excel file loaded successfully. Shape: {self.df.shape}")
            logger.info(f"Columns: {list(self.df.columns)}")
            
            # Display first few rows for inspection
            logger.info("First few rows of data:")
            logger.info(self.df.head().to_string())
            
            return True
        except Exception as e:
            logger.error(f"Error loading Excel file: {e}")
            return False
    
    def prepare_questions_data(self) -> List[Dict[str, Any]]:
        """
        Prepare questions data for database insertion
        This method needs to be customized based on actual Excel structure
        """
        questions_data = []
        
        if self.df is None:
            logger.error("No data loaded. Please load Excel file first.")
            return questions_data
        
        # Example implementation - adjust based on actual Excel structure
        # Assuming the Excel has columns that map to questions
        try:
            # If there's a question column, extract unique questions
            if 'Question' in self.df.columns:
                unique_questions = self.df['Question'].unique()
                for i, question in enumerate(unique_questions):
                    questions_data.append({
                        'question': str(question),
                        'tag': self.df['Tag'][i] if 'Tag' in self.df.columns else 'default'  # Default tag, adjust as needed
                    })
            else:
                # If no direct question column, you might need to process differently
                logger.warning("No 'question' column found. Please customize the data preparation logic.")
                
        except Exception as e:
            logger.error(f"Error preparing questions data: {e}")
        
        return questions_data
    
    def prepare_responses_data(self, db_manager: DatabaseManager) -> List[Dict[str, Any]]:
        """
        Prepare responses data for database insertion
        This method handles multiple response columns (Response 1, Response 2, Response 3, Response 4)
        and creates separate data points for each response
        """
        responses_data = []
        
        if self.df is None:
            logger.error("No data loaded. Please load Excel file first.")
            return responses_data
        
        try:
            # Define the response columns to iterate over
            response_columns = ['Response 1', 'Response 2', 'Response 3', 'Response 4']
            rating_columns = ['Rating 1', 'Rating 2', 'Rating 3', 'Rating 4']
            
            # Process each row in the dataframe
            for index, row in self.df.iterrows():
                if 'Question' in row and pd.notna(row['Question']):
                    question_id = db_manager.get_question_id_by_text(str(row['Question']))
                    if question_id:
                        # Iterate over all response columns
                        for i, response_col in enumerate(response_columns):
                            rating_col = rating_columns[i]
                            
                            # Check if response column exists and has a value
                            if response_col in row and pd.notna(row[response_col]) and str(row[response_col]).strip():
                                # Get the corresponding rating, default to 0 if not available
                                rating = 0
                                if rating_col in row and pd.notna(row[rating_col]):
                                    try:
                                        rating = int(row[rating_col])
                                    except (ValueError, TypeError):
                                        rating = 0
                                
                                # Create a separate response entry for this response
                                responses_data.append({
                                    'question_id': question_id,
                                    'response': str(row[response_col]).strip(),
                                    'rating': rating
                                })
                                
                                logger.debug(f"Added response for question ID {question_id}: {response_col} = {str(row[response_col]).strip()[:50]}...")
                    else:
                        logger.warning(f"Question ID not found for row {index}: {str(row['Question'])[:50]}...")
                        
        except Exception as e:
            logger.error(f"Error preparing responses data: {e}")
        
        logger.info(f"Prepared {len(responses_data)} response entries from Excel data")
        return responses_data

def main():
    """
    Main function to orchestrate the database setup and data ingestion
    """
    logger.info("Starting MongoDB Atlas database setup and data ingestion pipeline")
    
    # Initialize database manager
    db_manager = DatabaseManager()
    
    # Connect to database
    if not db_manager.connect():
        logger.error("Failed to connect to database. Exiting.")
        return
    
    # Create collections and indexes
    if not db_manager.create_collections_and_indexes():
        logger.error("Failed to create collections and indexes. Exiting.")
        return
    
    # Initialize Excel processor
    excel_processor = ExcelDataProcessor(r'SaaS_Audit_Questionnaire_80Qs_Final_Unique_Resolved.xlsx')
    
    # Load Excel data
    if not excel_processor.load_excel_data():
        logger.error("Failed to load Excel data. Exiting.")
        return
    
    # Prepare and insert questions data
    questions_data = excel_processor.prepare_questions_data()
    if questions_data:
        if not db_manager.insert_questions(questions_data):
            logger.error("Failed to insert questions data.")
    else:
        logger.warning("No questions data to insert.")
    
    # Prepare and insert responses data
    responses_data = excel_processor.prepare_responses_data(db_manager)
    if responses_data:
        if not db_manager.insert_responses(responses_data):
            logger.error("Failed to insert responses data.")
    else:
        logger.warning("No responses data to insert.")
    
    # Close connection
    db_manager.close_connection()
    
    logger.info("MongoDB Atlas database setup and data ingestion pipeline completed")

if __name__ == "__main__":
    main()