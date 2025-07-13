# Document Analyzer Agent

This agent demonstrates how to work with the new file content format where uploaded files (especially PDFs) have their content automatically included in the message body.

## Features

- **Direct Content Access**: Analyzes file content directly from the message without API calls
- **PDF Support**: Works with automatically extracted PDF text content
- **Multiple Analysis Types**: 
  - `summary`: Creates a content summary
  - `keywords`: Extracts most frequent keywords
  - `word_count`: Provides detailed statistics
  - `insights`: Generates document insights

## How It Works

When users upload files, the system now automatically includes the file content in the message body in this format:

```
=== UPLOADED FILES ===

--- FILE 1: document.pdf ---
File ID: 123e4567-e89b-12d3-a456-426614174000
Type: application/pdf
Content:
This is the extracted text content from the PDF file...

--- END FILE 1 ---

=== END UPLOADED FILES ===
```

This agent parses this format and analyzes the content directly, making it much faster and easier to work with file content.

## Usage

1. Upload a PDF or text file through the Files component
2. Send a message mentioning you want to analyze the document
3. The master agent will call this agent with the full message content
4. The agent will extract and analyze the file content directly

## Example Analysis Results

### Summary Analysis
```json
{
  "file_name": "report.pdf",
  "file_type": "application/pdf", 
  "content_length": 1250,
  "word_count": 230,
  "summary": "This quarterly report shows..."
}
```

### Keywords Analysis
```json
{
  "keywords": [
    {"word": "revenue", "frequency": 15},
    {"word": "growth", "frequency": 12},
    {"word": "market", "frequency": 8}
  ]
}
```

### Insights Analysis
```json
{
  "insights": [
    "✓ PDF content successfully extracted",
    "📄 Long document - detailed analysis available", 
    "📝 Document contains summary/conclusion sections"
  ]
}
```

## Setup

1. Get your agent JWT token from the GenAI system
2. Add the token to the `jwt_token` field in `main.py`
3. Install dependencies: `uv sync`
4. Run the agent: `python main.py`

## Benefits of This Approach

- **Faster**: No need for additional API calls to get file content
- **Simpler**: Content is directly available in the message
- **Automatic**: PDF text extraction happens automatically during upload
- **Efficient**: Reduces API overhead and latency 