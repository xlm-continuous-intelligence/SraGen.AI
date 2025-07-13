import requests
import json

# Sample data for testing the API
sample_data = {
    "session_id": "AUD-2024-001",
    "orgName": "Tech Solutions Inc",
    "question_response": [
        {
            "question": "Does the organization have a documented information security policy?",
            "response": "Yes, the organization has a comprehensive information security policy that is reviewed annually and approved by senior management.",
            "rating": 5
        },
        {
            "question": "Are access controls properly implemented for all systems?",
            "response": "Most systems have proper access controls, but some legacy systems need updates to meet current standards.",
            "rating": 3
        },
        {
            "question": "Is incident response procedure documented and tested?",
            "response": "No documented incident response procedure exists, and no testing has been performed.",
            "rating": 1
        },
        {
            "question": "Are regular security awareness training sessions conducted?",
            "response": "Training is conducted quarterly with good attendance, but could be improved with more interactive content.",
            "rating": 4
        },
        {
            "question": "Is data backup and recovery procedure adequate?",
            "response": "Backup procedures are in place and tested monthly. Recovery time objectives are met consistently.",
            "rating": 5
        }
    ]
}

def test_api():
    """Test the FastAPI endpoint"""
    # API endpoint URL
    url = "http://localhost:10001/generate-pdf-report"
    
    try:
        # Make POST request to generate PDF
        response = requests.post(url, json=sample_data)
        
        if response.status_code == 200:
            # Save the PDF file
            filename = f"AuditReport_for_{sample_data['orgName'].replace(' ', '_')}.pdf"
            with open(filename, 'wb') as f:
                f.write(response.content)
            print(f"PDF report generated successfully: {filename}")
        else:
            print(f"Error: {response.status_code}")
            print(response.text)
            
    except requests.exceptions.ConnectionError:
        print("Error: Could not connect to the API. Make sure the FastAPI server is running.")
    except Exception as e:
        print(f"Error: {str(e)}")

def test_health_check():
    """Test the health check endpoint"""
    try:
        response = requests.get("http://localhost:10001/health")
        if response.status_code == 200:
            print("Health check passed:", response.json())
        else:
            print("Health check failed:", response.status_code)
    except requests.exceptions.ConnectionError:
        print("Error: Could not connect to the API. Make sure the FastAPI server is running.")

if __name__ == "__main__":
    print("Testing FastAPI PDF Report Generator...")
    print("\n1. Testing health check...")
    test_health_check()
    
    print("\n2. Testing PDF generation...")
    test_api() 