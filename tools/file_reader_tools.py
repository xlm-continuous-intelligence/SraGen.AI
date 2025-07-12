import os
import pathlib
import base64
import io
from fastmcp import FastMCP

try:
    import pdfplumber
    HAS_PDFPLUMBER = True
except ImportError:
    HAS_PDFPLUMBER = False

try:
    from docx import Document
    HAS_DOCX = True
except ImportError:
    HAS_DOCX = False

# Define the MCP container
mcp = FastMCP("FileReader")

@mcp.tool()
def read_file_content(file_content: str, file_name: str, content_encoding: str = "base64") -> str:
    """
    Read content from various file formats including PDF, DOCX, and text files.
    
    Args:
        file_content: The file content (base64 encoded for binary files, plain text for text files)
        file_name: Name of the file with extension (used to determine file type)
        content_encoding: Encoding of the file_content ("base64", "utf-8", "raw")
        
    Returns:
        The text content of the file
    """
    
    if not file_content:
        return "Error: No file content provided."
    
    if not file_name:
        return "Error: No file name provided."
    
    # Get file extension
    file_extension = pathlib.Path(file_name).suffix.lower()
    
    try:
        if file_extension == '.pdf':
            return _read_pdf_content(file_content, content_encoding)
        elif file_extension == '.docx':
            return _read_docx_content(file_content, content_encoding)
        else:
            # Try to read as text file for all other extensions
            return _read_text_content(file_content, content_encoding)
            
    except Exception as e:
        return f"Error reading file '{file_name}': {str(e)}"

def _decode_content(content: str, encoding: str) -> bytes:
    """Decode content based on encoding type"""
    if encoding == "base64":
        try:
            return base64.b64decode(content)
        except Exception:
            raise ValueError("Invalid base64 content")
    elif encoding == "utf-8":
        return content.encode('utf-8')
    elif encoding == "raw":
        # Assume content is already bytes if it's a string
        return content.encode('utf-8') if isinstance(content, str) else content
    else:
        raise ValueError(f"Unsupported encoding: {encoding}")

def _read_pdf_content(file_content: str, content_encoding: str) -> str:
    """Read PDF file content from bytes"""
    if not HAS_PDFPLUMBER:
        return "Error: pdfplumber library not available."
    
    try:
        # Decode the content to bytes
        pdf_bytes = _decode_content(file_content, content_encoding)
        
        # Create a BytesIO object from the bytes
        pdf_io = io.BytesIO(pdf_bytes)
        
        with pdfplumber.open(pdf_io) as pdf:
            text = ""
            for page in pdf.pages:
                page_text = page.extract_text()
                if page_text:
                    text += page_text + "\n"
            return text.strip() if text else "No text content found in PDF."
    except Exception as e:
        return f"Error: Could not read PDF content: {str(e)}"

def _read_docx_content(file_content: str, content_encoding: str) -> str:
    """Read DOCX file content from bytes"""
    if not HAS_DOCX:
        return "Error: python-docx library not available."
    
    try:
        # Decode the content to bytes
        docx_bytes = _decode_content(file_content, content_encoding)
        
        # Create a BytesIO object from the bytes
        docx_io = io.BytesIO(docx_bytes)
        
        doc = Document(docx_io)
        text = ""
        
        # Read paragraphs
        for paragraph in doc.paragraphs:
            text += paragraph.text + "\n"
        
        # Read tables
        for table in doc.tables:
            for row in table.rows:
                row_text = [cell.text.strip() for cell in row.cells]
                text += " | ".join(row_text) + "\n"
        
        return text.strip() if text else "No text content found in DOCX."
    except Exception as e:
        return f"Error: Could not read DOCX content: {str(e)}"

def _read_text_content(file_content: str, content_encoding: str) -> str:
    """Read text file content"""
    try:
        if content_encoding == "base64":
            # Decode base64 first, then try different text encodings
            try:
                decoded_bytes = base64.b64decode(file_content)
                # Try different encodings
                encodings = ['utf-8', 'utf-16', 'latin-1', 'cp1252']
                for encoding in encodings:
                    try:
                        return decoded_bytes.decode(encoding)
                    except UnicodeDecodeError:
                        continue
                return "Error: Could not decode text content with any supported encoding."
            except Exception:
                return "Error: Invalid base64 content for text file."
        else:
            # Content is already text
            return file_content
    except Exception as e:
        return f"Error: Could not read text content: {str(e)}"

@mcp.tool()
def read_file_from_path(file_path: str) -> str:
    """
    Read content from a file path (legacy support).
    
    Args:
        file_path: Path to the file to read
        
    Returns:
        The text content of the file
    """
    
    # Check if file exists
    if not os.path.exists(file_path):
        return f"Error: File '{file_path}' not found."
    
    try:
        # Read file and convert to base64 for binary files
        file_extension = pathlib.Path(file_path).suffix.lower()
        
        if file_extension in ['.pdf', '.docx']:
            # Read binary file and encode as base64
            with open(file_path, 'rb') as f:
                file_content = base64.b64encode(f.read()).decode('utf-8')
            return read_file_content(file_content, file_path, "base64")
        else:
            # Read text file directly
            encodings = ['utf-8', 'utf-16', 'latin-1', 'cp1252']
            for encoding in encodings:
                try:
                    with open(file_path, 'r', encoding=encoding) as f:
                        file_content = f.read()
                    return read_file_content(file_content, file_path, "utf-8")
                except UnicodeDecodeError:
                    continue
            return f"Error: Could not decode file '{file_path}' with any supported encoding."
            
    except Exception as e:
        return f"Error reading file '{file_path}': {str(e)}"

if __name__ == "__main__":
    mcp.run(transport="http", host="0.0.0.0", port=9001)
 