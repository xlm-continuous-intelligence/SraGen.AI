import sqlite3
import pandas as pd
import logging
from typing import Optional, List, Dict, Any
import os

# SQLite Database Configuration
DATABASE_CONFIG = {
    'database_path': 'Knowledgebase/sragen_db.sqlite',
    'timeout': 30.0  # Connection timeout in seconds
}
 
# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)
 
class DatabaseManager:
    def __init__(self, database_path: str = None):
        """
        Initialize database connection parameters for SQLite
        """
        self.database_path = database_path or DATABASE_CONFIG['database_path']
        self.timeout = DATABASE_CONFIG['timeout']
        self.connection = None
        self.cursor = None
   
    def connect(self) -> bool:
        """
        Establish connection to SQLite database
        """
        try:
            # Create directory if it doesn't exist
            os.makedirs(os.path.dirname(self.database_path), exist_ok=True)
            
            # Connect to SQLite database (creates file if it doesn't exist)
            self.connection = sqlite3.connect(
                self.database_path,
                timeout=self.timeout
            )
           
            if self.connection:
                self.cursor = self.connection.cursor()
                
                # Enable foreign key support
                self.cursor.execute("PRAGMA foreign_keys = ON")
                
                logger.info(f"Successfully connected to SQLite database: {self.database_path}")
                return True
        except Exception as e:
            logger.error(f"Error connecting to SQLite: {e}")
            return False
   
    def create_tables(self) -> bool:
        """
        Create the questions and responses tables based on the schema
        SQLite uses AUTOINCREMENT for primary keys
        """
        try:
            # Create questions table
            questions_table_query = """
            CREATE TABLE IF NOT EXISTS questions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                question TEXT,
                tag TEXT
            )
            """
           
            # Create responses table
            responses_table_query = """
            CREATE TABLE IF NOT EXISTS responses (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                question_id INTEGER,
                response TEXT,
                rating INTEGER,
                FOREIGN KEY (question_id) REFERENCES questions(id)
            )
            """
           
            self.cursor.execute(questions_table_query)
            self.cursor.execute(responses_table_query)
            self.connection.commit()
           
            logger.info("Tables created successfully")
            return True
           
        except Exception as e:
            logger.error(f"Error creating tables: {e}")
            return False
   
    def insert_questions(self, questions_data: List[Dict[str, Any]]) -> bool:
        """
        Insert questions data into the questions table
        """
        try:
            if not questions_data:
                logger.warning("No questions data to insert")
                return True
                
            # Use parameterized queries for better security and handling
            insert_query = "INSERT INTO questions (question, tag) VALUES (?, ?)"
            
            # Prepare data for batch insert
            values = []
            for question_data in questions_data:
                values.append((
                    question_data.get('question', ''),
                    question_data.get('tag', '')
                ))
            
            # Execute batch insert
            self.cursor.executemany(insert_query, values)
            self.connection.commit()
            logger.info(f"Inserted {len(questions_data)} questions successfully")
           
            return True
           
        except Exception as e:
            logger.error(f"Error inserting questions: {e}")
            return False
   
    def insert_responses(self, responses_data: List[Dict[str, Any]]) -> bool:
        """
        Insert responses data into the responses table
        """
        try:
            if not responses_data:
                logger.warning("No responses data to insert")
                return True
                
            # Use parameterized queries for better security and handling
            insert_query = "INSERT INTO responses (question_id, response, rating) VALUES (?, ?, ?)"
            
            # Prepare data for batch insert
            values = []
            for response_data in responses_data:
                values.append((
                    response_data.get('question_id', 0),
                    response_data.get('response', ''),
                    response_data.get('rating', 0)
                ))
            
            # Execute batch insert
            self.cursor.executemany(insert_query, values)
            self.connection.commit()
            logger.info(f"Inserted {len(responses_data)} responses successfully")
           
            return True
           
        except Exception as e:
            logger.error(f"Error inserting responses: {e}")
            return False
   
    def get_question_id_by_text(self, question_text: str) -> Optional[int]:
        """
        Get question ID by question text
        """
        try:
            # Use parameterized query for better security
            self.cursor.execute("SELECT id FROM questions WHERE question = ?", (question_text,))
            result = self.cursor.fetchone()
            return result[0] if result else None
        except Exception as e:
            logger.error(f"Error getting question ID: {e}")
            return None
   
    def close_connection(self):
        """
        Close database connection
        """
        if self.cursor:
            self.cursor.close()
        if self.connection:
            self.connection.close()
            logger.info("SQLite database connection closed")
 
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
                        'tag': self.df['Tag'][i]  # Default tag, adjust as needed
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
    logger.info("Starting database setup and data ingestion pipeline")
   
    # Initialize database manager
    db_manager = DatabaseManager()
   
    # Connect to database
    if not db_manager.connect():
        logger.error("Failed to connect to database. Exiting.")
        return
   
    # Create tables
    if not db_manager.create_tables():
        logger.error("Failed to create tables. Exiting.")
        return
   
    # Initialize Excel processor
    excel_processor = ExcelDataProcessor('Full_GxP_Audit_Responses 1.xlsx')
   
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
   
    logger.info("Database setup and data ingestion pipeline completed")
 
if __name__ == "__main__":
    main()