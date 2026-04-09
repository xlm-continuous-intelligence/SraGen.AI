from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel
from typing import List
import json
import os
import tempfile
from generate_pdf_report import PDFReportGenerator

app = FastAPI(title="PDF Report Generator API", version="1.0.0")


class QuestionResponse(BaseModel):
    question: str
    response: str
    rating: int


class ReportRequest(BaseModel):
    session_id: str
    orgName: str
    question_response: List[QuestionResponse]


@app.post("/generate-pdf-report")
async def generate_pdf_report(report_data: ReportRequest):
    """
    Generate a PDF report based on the provided JSON data.

    Args:
        report_data: JSON object containing session_id, orgName, and question_response list

    Returns:
        PDF file as FileResponse
    """
    try:
        # Create a temporary file for the JSON data
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".json", delete=False
        ) as temp_json:
            json.dump(report_data.dict(), temp_json, indent=2)
            temp_json_path = temp_json.name

        # Generate output filename based on orgName
        output_filename = f"AuditReport_for_{report_data.orgName.replace(' ', '_')}.pdf"

        # Create a temporary file for the PDF output
        with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as temp_pdf:
            temp_pdf_path = temp_pdf.name

        # Initialize PDF generator and generate the PDF
        generator = PDFReportGenerator()
        generator.generate_pdf(temp_json_path, temp_pdf_path)

        # Clean up temporary JSON file
        os.unlink(temp_json_path)

        # Return the PDF file
        return FileResponse(
            path=temp_pdf_path,
            filename=output_filename,
            media_type="application/pdf",
        )

    except Exception as e:
        import logging

        logging.getLogger(__name__).error(f"Error generating PDF report: {e}")
        raise HTTPException(
            status_code=500,
            detail="An internal error occurred while generating the report.",
        )


@app.get("/")
async def root():
    """
    Root endpoint providing API information.
    """
    return {
        "message": "PDF Report Generator API",
        "version": "1.0.0",
        "endpoints": {
            "/generate-pdf-report": "POST - Generate PDF report from JSON data"
        },
    }


@app.get("/health")
async def health_check():
    """
    Health check endpoint.
    """
    return {"status": "healthy"}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=10001)
