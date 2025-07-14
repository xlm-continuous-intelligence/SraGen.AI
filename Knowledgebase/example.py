#!/usr/bin/env python3
"""
Simple example script showing basic usage of the Audit Database.
This demonstrates the core functionality without the interactive interface.
"""
from audit_database import AuditDatabase

def main():
    """Basic example of using the AuditDatabase."""
    
    print("🎯 AUDIT DATABASE - BASIC EXAMPLE")
    print("=" * 50)
    
    # Initialize the database
    db = AuditDatabase("example_audit.db")
    
    # Add some auditees
    print("\n1. Adding auditees...")
    auditee1 = db.add_auditee("John Doe", "Tech Corp")
    auditee2 = db.add_auditee("Jane Smith", "Finance Inc")
    auditee3 = db.add_auditee("Mike Johnson", "Healthcare Ltd")
    
    print(f"   Added John Doe (ID: {auditee1})")
    print(f"   Added Jane Smith (ID: {auditee2})")
    print(f"   Added Mike Johnson (ID: {auditee3})")
    
    # Add some sessions
    print("\n2. Adding sessions...")

    # Sessions for John Doe
    if auditee1 is not None:
        session1 = db.add_session(auditee1, "How would you rate our software?", 8, 
                                 "Good overall, but needs performance improvements")
        session2 = db.add_session(auditee1, "User interface satisfaction", 7, 
                                 "Interface is okay but could be more intuitive")
    else:
        session1 = None
        session2 = None
        # Sessions for Jane Smith
        if auditee2 is not None:
            session3 = db.add_session(auditee2, "Financial reporting accuracy", 9, 
                                     "Very accurate reports, meets all our needs")
            session4 = db.add_session(auditee2, "Data security assessment", 10, 
                                     "Excellent security measures in place")
        else:
            session3 = None
            session4 = None

    # Sessions for Mike Johnson
    if auditee3 is not None:
        session5 = db.add_session(auditee3, "Healthcare compliance rating", 10, 
                                 "Fully compliant with all regulations")
    else:
        session5 = None

    print(f"   Added {sum(x is not None for x in [session1, session2, session3, session4, session5])} sessions")
    # Display all auditees
    print("\n3. All Auditees:")
    print("-" * 30)
    auditees = db.get_auditees()
    for auditee in auditees:
        print(f"   ID: {auditee[0]}, Name: {auditee[1]}, Org: {auditee[2]}")
    
    # Display all sessions
    print("\n4. All Sessions:")
    print("-" * 30)
    sessions = db.get_all_sessions()
    for session in sessions:
        print(f"   Session {session[0]}: {session[1]}")
        print(f"   Rating: {session[2]}, Response: {session[3]}")
        print(f"   Auditee: {session[4]} from {session[5]}")
        print()
    
    # Display sessions for a specific auditee
    if auditee1 is not None:
        print(f"\n5. Sessions for John Doe (ID: {auditee1}):")
        print("-" * 30)
        john_sessions = db.get_sessions_by_auditee(auditee1)
        for session in john_sessions:
            print(f"   Question: {session[1]}")
            print(f"   Rating: {session[2]}, Response: {session[3]}")
            print()
    else:
        print("\n5. Sessions for John Doe: (No auditee ID available)")
        print("-" * 30)
        print("   No sessions found for John Doe.")
    
    # Update a session
    if session1 is not None:
        print(f"\n6. Updating session {session1}...")
        db.update_session(session1, response_text="Updated: Software is good but needs UI improvements")
    else:
        print("\n6. No valid session to update for John Doe.")

    # Show updated session
    if auditee1 is not None:
        updated_sessions = db.get_sessions_by_auditee(auditee1)
        print("   Updated sessions for John Doe:")
    else:
        updated_sessions = []
        print("   No auditee ID available for John Doe. Cannot show updated sessions.")
    for session in updated_sessions:
        if session[0] == session1:
            print(f"   Question: {session[1]}")
            print(f"   Rating: {session[2]}, Response: {session[3]}")
    
    # Display statistics
    print("\n7. Database Statistics:")
    print("-" * 30)
    stats = db.get_database_stats()
    print(f"   Total Auditees: {stats['total_auditees']}")
    print(f"   Total Sessions: {stats['total_sessions']}")
    print(f"   Average Rating: {stats['average_rating']}")
    print(f"   Highest Rating: {stats['max_rating']}")
    print(f"   Lowest Rating: {stats['min_rating']}")
    
    print("\n✅ Example completed successfully!")
    print(f"📁 Database saved as: example_audit.db")
    
    # Example of error handling
    print("\n8. Error Handling Example:")
    try:
        # Try to add session for non-existent auditee
        db.add_session(999, "Test question", 5, "Test response")
    except Exception as e:
        print(f"   ❌ Error caught: {str(e)}")
    
    print("\n🎉 All examples completed!")

if __name__ == "__main__":
    main() 