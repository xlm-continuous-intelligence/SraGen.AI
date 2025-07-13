#!/usr/bin/env python3
"""
Main script to demonstrate the Audit Database functionality.
This script shows how to use the AuditDatabase class to manage auditees and sessions.
"""

from audit_database import AuditDatabase
import sys

def print_header(title):
    """Print a formatted header."""
    print(f"\n{'='*60}")
    print(f"  {title}")
    print(f"{'='*60}")

def print_separator():
    """Print a separator line for better readability."""
    print("-" * 60)

def display_auditees(db):
    """Display all auditees in the database."""
    print("\n📋 AUDITEES:")
    print_separator()
    auditees = db.get_auditees()
    if auditees:
        print(f"{'ID':<5} {'Name':<25} {'Organization':<30}")
        print("-" * 60)
        for auditee in auditees:
            print(f"{auditee[0]:<5} {auditee[1]:<25} {auditee[2]:<30}")
    else:
        print("No auditees found.")
    print_separator()

def display_sessions(db):
    """Display all sessions in the database."""
    print("\n📝 SESSIONS:")
    print_separator()
    sessions = db.get_all_sessions()
    if sessions:
        for session in sessions:
            print(f"Session ID: {session[0]}")
            print(f"Question: {session[1]}")
            print(f"Rating: {session[2] if session[2] is not None else 'Not rated'}")
            print(f"Response: {session[3] if session[3] else 'No response yet'}")
            print(f"Auditee: {session[4]} from {session[5]}")
            print("-" * 40)
    else:
        print("No sessions found.")
    print_separator()

def display_stats(db):
    """Display database statistics."""
    print("\n📊 DATABASE STATISTICS:")
    print_separator()
    stats = db.get_database_stats()
    print(f"Total Auditees: {stats['total_auditees']}")
    print(f"Total Sessions: {stats['total_sessions']}")
    print(f"Average Rating: {stats['average_rating']}")
    print(f"Highest Rating: {stats['max_rating']}")
    print(f"Lowest Rating: {stats['min_rating']}")
    print_separator()

def add_sample_data(db):
    """Add sample data to the database."""
    print("\n🔄 Adding sample data...")
    
    # Add auditees
    auditee1_id = db.add_auditee("Alice Johnson", "Tech Solutions Inc.")
    auditee2_id = db.add_auditee("Bob Smith", "Financial Services LLC")
    auditee3_id = db.add_auditee("Carol Davis", "Healthcare Systems Corp")
    
    # Add sessions for Alice Johnson
    db.add_session(auditee1_id, "How would you rate our system performance?", 8, 
                   "The system performs well overall, but there are occasional slowdowns during peak hours.")
    
    db.add_session(auditee1_id, "What improvements would you suggest for our software?", 7, 
                   "Better user interface design and more intuitive navigation would be beneficial.")
    
    # Add sessions for Bob Smith
    db.add_session(auditee2_id, "Rate your satisfaction with our financial reporting tools", 9, 
                   "Very satisfied with the accuracy and comprehensiveness of the financial reports.")
    
    db.add_session(auditee2_id, "How would you rate the security of our platform?", 10, 
                   "Outstanding security measures. All compliance requirements are met.")
    
    # Add sessions for Carol Davis
    db.add_session(auditee3_id, "Compliance with healthcare regulations assessment", 10, 
                   "Fully compliant with all HIPAA and healthcare industry standards.")
    
    db.add_session(auditee3_id, "User experience rating for medical staff", 8, 
                   "Good user experience overall, though some features could be more accessible.")
    
    print("✅ Sample data added successfully!")

def interactive_menu():
    """Show the interactive menu options."""
    print("\n🎯 INTERACTIVE MENU:")
    print("1. Add new auditee")
    print("2. Add new session")
    print("3. View all auditees")
    print("4. View all sessions")
    print("5. View sessions by auditee")
    print("6. Update session")
    print("7. Delete session")
    print("8. Delete auditee")
    print("9. View database statistics")
    print("10. Exit")
    print("-" * 30)

def interactive_mode(db):
    """Interactive mode for database operations."""
    while True:
        interactive_menu()
        choice = input("Enter your choice (1-10): ").strip()
        
        try:
            if choice == "1":
                print("\n➕ ADD NEW AUDITEE")
                name = input("Enter auditee name: ").strip()
                org = input("Enter organization name: ").strip()
                if name and org:
                    auditee_id = db.add_auditee(name, org)
                    print(f"✅ Auditee '{name}' added with ID: {auditee_id}")
                else:
                    print("❌ Both name and organization are required.")
            
            elif choice == "2":
                print("\n➕ ADD NEW SESSION")
                display_auditees(db)
                auditee_id = int(input("Enter auditee ID: "))
                
                # Verify auditee exists
                auditee = db.get_auditee_by_id(auditee_id)
                if not auditee:
                    print("❌ Auditee not found!")
                    continue
                
                question = input("Enter question: ").strip()
                if not question:
                    print("❌ Question is required.")
                    continue
                
                rating_input = input("Enter rating (1-10, optional): ").strip()
                rating = int(rating_input) if rating_input.isdigit() and 1 <= int(rating_input) <= 10 else None
                
                response = input("Enter response (optional): ").strip()
                response = response if response else None
                
                session_id = db.add_session(auditee_id, question, rating, response)
                print(f"✅ Session added with ID: {session_id}")
            
            elif choice == "3":
                display_auditees(db)
            
            elif choice == "4":
                display_sessions(db)
            
            elif choice == "5":
                print("\n🔍 VIEW SESSIONS BY AUDITEE")
                display_auditees(db)
                auditee_id = int(input("Enter auditee ID: "))
                sessions = db.get_sessions_by_auditee(auditee_id)
                if sessions:
                    print(f"\n📝 Sessions for Auditee ID {auditee_id}:")
                    print_separator()
                    for session in sessions:
                        print(f"Session ID: {session[0]}")
                        print(f"Question: {session[1]}")
                        print(f"Rating: {session[2] if session[2] is not None else 'Not rated'}")
                        print(f"Response: {session[3] if session[3] else 'No response yet'}")
                        print("-" * 40)
                else:
                    print(f"No sessions found for auditee ID {auditee_id}")
            
            elif choice == "6":
                print("\n✏️ UPDATE SESSION")
                display_sessions(db)
                session_id = int(input("Enter session ID to update: "))
                
                print("Leave blank to keep current value:")
                question = input("New question: ").strip()
                rating_input = input("New rating (1-10): ").strip()
                response = input("New response: ").strip()
                
                question = question if question else None
                rating = int(rating_input) if rating_input.isdigit() and 1 <= int(rating_input) <= 10 else None
                response = response if response else None
                
                db.update_session(session_id, question, rating, response)
                print("✅ Session updated successfully!")
            
            elif choice == "7":
                print("\n🗑️ DELETE SESSION")
                display_sessions(db)
                session_id = int(input("Enter session ID to delete: "))
                confirm = input(f"Are you sure you want to delete session {session_id}? (y/N): ").strip().lower()
                if confirm == 'y':
                    db.delete_session(session_id)
                    print("✅ Session deleted successfully!")
                else:
                    print("❌ Deletion cancelled.")
            
            elif choice == "8":
                print("\n🗑️ DELETE AUDITEE")
                display_auditees(db)
                auditee_id = int(input("Enter auditee ID to delete: "))
                confirm = input(f"Are you sure you want to delete auditee {auditee_id} and ALL their sessions? (y/N): ").strip().lower()
                if confirm == 'y':
                    db.delete_auditee(auditee_id)
                    print("✅ Auditee and all associated sessions deleted successfully!")
                else:
                    print("❌ Deletion cancelled.")
            
            elif choice == "9":
                display_stats(db)
            
            elif choice == "10":
                print("\n👋 Thank you for using the Audit Database System!")
                break
            
            else:
                print("❌ Invalid choice. Please try again.")
                
        except ValueError:
            print("❌ Invalid input. Please enter valid numbers where required.")
        except Exception as e:
            print(f"❌ An error occurred: {str(e)}")

def main():
    """Main function to run the audit database demo."""
    print_header("🎯 AUDIT DATABASE SYSTEM")
    print("SQLite Database Management System for Audit Sessions")
    
    # Initialize database
    try:
        db = AuditDatabase("audit_system.db")
        print("✅ Database initialized successfully!")
    except Exception as e:
        print(f"❌ Error initializing database: {str(e)}")
        sys.exit(1)
    
    # Check if database is empty
    stats = db.get_database_stats()
    if stats['total_auditees'] == 0:
        print("\n📋 Database is empty. Would you like to add sample data?")
        choice = input("Enter 'y' for yes, 'n' for no: ").strip().lower()
        if choice == 'y':
            add_sample_data(db)
    
    # Display current data
    display_stats(db)
    
    # Ask user what they want to do
    print("\nWhat would you like to do?")
    print("1. View current data")
    print("2. Start interactive mode")
    print("3. Exit")
    
    choice = input("Enter your choice (1-3): ").strip()
    
    if choice == "1":
        display_auditees(db)
        display_sessions(db)
        print("\n🚀 Starting interactive mode...")
        interactive_mode(db)
    elif choice == "2":
        interactive_mode(db)
    elif choice == "3":
        print("👋 Goodbye!")
    else:
        print("Invalid choice. Starting interactive mode...")
        interactive_mode(db)

if __name__ == "__main__":
    main() 