import sqlite3
from typing import List, Tuple, Optional

class AuditDatabase:
    def __init__(self, db_path: str = "audit_system.db"):
        """Initialize the database connection and create tables if they don't exist."""
        self.db_path = db_path
        self.create_tables()
    
    def get_connection(self):
        """Get a database connection."""
        return sqlite3.connect(self.db_path)
    
    def create_tables(self):
        """Create the auditees and session tables based on the schema."""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        # Create auditees table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS auditees (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                auditee_name VARCHAR(255) NOT NULL,
                org_name VARCHAR(255) NOT NULL
            )
        ''')
        
        # Create session table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS session (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                auditee_id INTEGER NOT NULL,
                question TEXT NOT NULL,
                associated_rating INTEGER,
                response_text TEXT,
                FOREIGN KEY (auditee_id) REFERENCES auditees(id)
            )
        ''')
        
        # Create index for better performance
        cursor.execute('''
            CREATE INDEX IF NOT EXISTS idx_session_auditee_id ON session(auditee_id)
        ''')
        
        conn.commit()
        conn.close()
        print("✅ Database tables created successfully!")
    
    def add_auditee(self, auditee_name: str, org_name: str) -> Optional[int]:
        """Add a new auditee and return the ID."""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT INTO auditees (auditee_name, org_name) 
            VALUES (?, ?)
        ''', (auditee_name, org_name))
        
        auditee_id = cursor.lastrowid
        conn.commit()
        conn.close()
        
        return auditee_id
    
    def get_auditees(self) -> List[Tuple]:
        """Get all auditees."""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        cursor.execute('SELECT id, auditee_name, org_name FROM auditees ORDER BY id')
        auditees = cursor.fetchall()
        
        conn.close()
        return auditees
    
    def get_auditee_by_id(self, auditee_id: int) -> Optional[Tuple]:
        """Get a specific auditee by ID."""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        cursor.execute('SELECT id, auditee_name, org_name FROM auditees WHERE id = ?', (auditee_id,))
        auditee = cursor.fetchone()
        
        conn.close()
        return auditee
    
    def add_session(self, auditee_id: int, question: str, associated_rating: int = 0, response_text: Optional[str] = None) -> Optional[int]:
        """Add a new session record and return the ID."""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT INTO session (auditee_id, question, associated_rating, response_text) 
            VALUES (?, ?, ?, ?)
        ''', (auditee_id, question, associated_rating, response_text))
        
        session_id = cursor.lastrowid
        conn.commit()
        conn.close()
        
        return session_id
    
    def get_sessions_by_auditee(self, auditee_id: int) -> List[Tuple]:
        """Get all sessions for a specific auditee."""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT s.id, s.question, s.associated_rating, s.response_text, a.auditee_name, a.org_name
            FROM session s
            JOIN auditees a ON s.auditee_id = a.id
            WHERE s.auditee_id = ?
            ORDER BY s.id
        ''', (auditee_id,))
        
        sessions = cursor.fetchall()
        conn.close()
        return sessions
    
    def get_all_sessions(self) -> List[Tuple]:
        """Get all sessions with auditee information."""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT s.id, s.question, s.associated_rating, s.response_text, 
                   a.auditee_name, a.org_name, s.auditee_id
            FROM session s
            JOIN auditees a ON s.auditee_id = a.id
            ORDER BY s.id
        ''')
        
        sessions = cursor.fetchall()
        conn.close()
        return sessions
    
    def update_session(self, session_id: int, question: Optional[str ]= None, associated_rating: Optional[int] = None, response_text: Optional[str] = None):
        """Update a session's details."""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        # Build dynamic update query
        updates = []
        values = []
        
        if question is not None:
            updates.append("question = ?")
            values.append(question)
        
        if associated_rating is not None:
            updates.append("associated_rating = ?")
            values.append(associated_rating)
        
        if response_text is not None:
            updates.append("response_text = ?")
            values.append(response_text)
        
        if updates:
            values.append(session_id)
            query = f"UPDATE session SET {', '.join(updates)} WHERE id = ?"
            cursor.execute(query, values)
            conn.commit()
        
        conn.close()
    
    def delete_session(self, session_id: int):
        """Delete a session."""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        cursor.execute('DELETE FROM session WHERE id = ?', (session_id,))
        conn.commit()
        conn.close()
    
    def delete_auditee(self, auditee_id: int):
        """Delete an auditee and all associated sessions."""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        # Delete sessions first (due to foreign key constraint)
        cursor.execute('DELETE FROM session WHERE auditee_id = ?', (auditee_id,))
        
        # Delete auditee
        cursor.execute('DELETE FROM auditees WHERE id = ?', (auditee_id,))
        
        conn.commit()
        conn.close()
    
    def get_database_stats(self) -> dict:
        """Get basic statistics about the database."""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        cursor.execute('SELECT COUNT(*) FROM auditees')
        auditee_count = cursor.fetchone()[0]
        
        cursor.execute('SELECT COUNT(*) FROM session')
        session_count = cursor.fetchone()[0]
        
        cursor.execute('SELECT AVG(associated_rating) FROM session WHERE associated_rating IS NOT NULL')
        avg_rating = cursor.fetchone()[0]
        
        cursor.execute('SELECT MAX(associated_rating) FROM session WHERE associated_rating IS NOT NULL')
        max_rating = cursor.fetchone()[0]
        
        cursor.execute('SELECT MIN(associated_rating) FROM session WHERE associated_rating IS NOT NULL')
        min_rating = cursor.fetchone()[0]
        
        conn.close()
        
        return {
            'total_auditees': auditee_count,
            'total_sessions': session_count,
            'average_rating': round(avg_rating, 2) if avg_rating else 0,
            'max_rating': max_rating if max_rating else 0,
            'min_rating': min_rating if min_rating else 0
        }