# PDF Report Generator API

A FastAPI application that generates PDF audit reports from JSON data.

## Features

- Generate PDF audit reports from JSON input
- Customizable organization name in filename
- RESTful API with automatic documentation
- Health check endpoint
- Clean temporary file management

## Installation

1. Install dependencies:
```bash
pip install -r requirements.txt
```

## Usage

### Running the API Server

Start the FastAPI server:
```bash
python app.py
```

The server will start on `http://localhost:10001`

### API Endpoints

#### Generate PDF Report
- **URL:** `POST /generate-pdf-report`
- **Content-Type:** `application/json`
- **Response:** PDF file download

#### Health Check
- **URL:** `GET /health`
- **Response:** JSON health status

#### API Documentation
- **Swagger UI:** `http://localhost:10001/docs`
- **ReDoc:** `http://localhost:10001/redoc`

### JSON Request Format

```json
{
  "session_id": "AUD-2024-001",
  "orgName": "Tech Solutions Inc",
  "question_response": [
    {
      "question": "Does the organization have a documented information security policy?",
      "response": "Yes, the organization has a comprehensive information security policy.",
      "rating": 5
    },
    {
      "question": "Are access controls properly implemented?",
      "response": "Most systems have proper access controls, but some need updates.",
      "rating": 3
    }
  ]
}
```

### Rating Scale

- `1`: Critical
- `2`: Major
- `3`: Minor
- `4`: Recommendations
- `5`: Satisfactory

### Output File Naming

The generated PDF will be named: `AuditReport_for_{orgName}.pdf`

Example: `AuditReport_for_Tech_Solutions_Inc.pdf`

## Testing

Run the test script to verify the API:
```bash
python test_api.py
```

## Example Usage with cURL

```bash
curl -X POST "http://localhost:10001/generate-pdf-report" \
  -H "Content-Type: application/json" \
  -d '{
    "session_id": "AUD-2024-001",
    "orgName": "Sample Organization",
    "question_response": [
      {
        "question": "Sample question?",
        "response": "Sample response",
        "rating": 5
      }
    ]
  }' \
  --output "AuditReport_for_Sample_Organization.pdf"
```

## Example Usage with Python

```python
import requests

data = {
    "session_id": "AUD-2024-001",
    "orgName": "My Organization",
    "question_response": [
        {
            "question": "Sample audit question?",
            "response": "Sample audit response",
            "rating": 4
        }
    ]
}

response = requests.post("http://localhost:10001/generate-pdf-report", json=data)

if response.status_code == 200:
    with open("AuditReport_for_My_Organization.pdf", "wb") as f:
        f.write(response.content)
    print("PDF generated successfully!")
```

## File Structure

```
.
├── app.py                     # FastAPI application
├── generate_pdf_report.py     # PDF generation logic
├── test_api.py               # Test script
├── requirements.txt          # Dependencies
├── sample_data.json         # Sample JSON data
├── auth-logo.jpg            # Logo file for PDF header
└── README.md               # This file
```

## Error Handling

The API returns appropriate HTTP status codes:
- `200`: Success - PDF generated and returned
- `500`: Internal Server Error - Check the error message in response

## Requirements

- Python 3.7+
- FastAPI
- uvicorn
- fpdf2
- requests (for testing)

## Notes

- The API uses temporary files for processing and automatically cleans them up
- Logo file (`auth-logo.jpg`) should be in the same directory as the application
- The PDF generation preserves the original formatting and styling from the standalone script 