import asyncio
import re
from typing import Annotated, Dict, Any
from genai_session.session import GenAISession
from genai_session.utils.context import GenAIContext

session = GenAISession(
    jwt_token="eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiI4MzZkYTY4ZC04NzQ5LTRjMTctOGRlNC1jZWI4MGNkZTA1NjEiLCJleHAiOjI1MzQwMjMwMDc5OSwidXNlcl9pZCI6ImJjMDdhODBiLWYxNmEtNGY0YS04Nzk2LWFjNzRhOWU0ZjU5OCJ9.IYWR_IjM1uYqpVOucs3Y9cr65CsTEGjN9t5tSW3k9I8"  # Add your agent JWT here
)


@session.bind(
    name="document_analyzer", 
    description="Analyze document content directly from the message body - supports PDFs with automatic text extraction"
)
async def analyze_document_content(
    agent_context: GenAIContext,
    user_message: Annotated[str, "The full user message containing file content"],
    analysis_type: Annotated[str, "Type of analysis: 'summary', 'keywords', 'word_count', 'insights'"] = "summary"
) -> Dict[str, Any]:
    """
    Analyze document content that is automatically embedded in the user message.
    This agent works with the new file content format where PDF text is extracted and included directly.
    """
    
    try:
        # Look for the file content section in the message
        if "=== UPLOADED FILES ===" not in user_message:
            return {
                "error": "No files found in the message",
                "message": "Please upload a file to analyze"
            }
        
        # Extract file content sections
        files_section = user_message.split("=== UPLOADED FILES ===")[1].split("=== END UPLOADED FILES ===")[0]
        
        # Parse individual files
        file_matches = re.findall(r"--- FILE (\d+): (.+?) ---\nFile ID: (.+?)\nType: (.+?)\nContent:\n(.*?)\n--- END FILE \d+ ---", files_section, re.DOTALL)
        
        if not file_matches:
            return {
                "error": "No file content found",
                "message": "Files may not have extractable content"
            }
        
        results = []
        
        for file_num, file_name, file_id, file_type, content in file_matches:
            if content.strip() == "No text content extracted from this file":
                results.append({
                    "file_name": file_name,
                    "file_id": file_id,
                    "file_type": file_type,
                    "error": "No text content available for analysis"
                })
                continue
            
            # Perform analysis based on type
            analysis_result = {
                "file_name": file_name,
                "file_id": file_id,
                "file_type": file_type,
                "content_length": len(content),
                "word_count": len(content.split())
            }
            
            if analysis_type == "summary":
                # Create a summary (first 300 characters + last 100 characters)
                if len(content) > 400:
                    summary = content[:300] + "\n...\n" + content[-100:]
                else:
                    summary = content
                analysis_result["summary"] = summary
                
            elif analysis_type == "keywords":
                # Extract keywords (words longer than 4 characters, most frequent)
                words = re.findall(r'\b[a-zA-Z]{5,}\b', content.lower())
                word_freq = {}
                for word in words:
                    word_freq[word] = word_freq.get(word, 0) + 1
                
                top_keywords = sorted(word_freq.items(), key=lambda x: x[1], reverse=True)[:10]
                analysis_result["keywords"] = [{"word": word, "frequency": freq} for word, freq in top_keywords]
                
            elif analysis_type == "word_count":
                # Detailed word analysis
                sentences = len(re.findall(r'[.!?]+', content))
                paragraphs = len([p for p in content.split('\n\n') if p.strip()])
                unique_words = len(set(content.lower().split()))
                
                analysis_result["detailed_stats"] = {
                    "total_words": len(content.split()),
                    "unique_words": unique_words,
                    "sentences": sentences,
                    "paragraphs": paragraphs,
                    "characters": len(content),
                    "characters_no_spaces": len(content.replace(' ', ''))
                }
                
            elif analysis_type == "insights":
                # Generate insights about the document
                insights = []
                
                if file_type == "application/pdf":
                    insights.append("✓ PDF content successfully extracted")
                
                if len(content.split()) > 1000:
                    insights.append("📄 Long document - detailed analysis available")
                elif len(content.split()) < 100:
                    insights.append("📋 Short document - quick overview")
                
                # Check for common patterns
                if re.search(r'\b(summary|conclusion|abstract)\b', content, re.IGNORECASE):
                    insights.append("📝 Document contains summary/conclusion sections")
                
                if re.search(r'\b(figure|table|chart)\b', content, re.IGNORECASE):
                    insights.append("📊 Document references figures/tables/charts")
                
                if re.search(r'\b(email|phone|address)\b', content, re.IGNORECASE):
                    insights.append("📞 Document contains contact information")
                
                analysis_result["insights"] = insights
                analysis_result["content_preview"] = content[:200] + "..." if len(content) > 200 else content
            
            results.append(analysis_result)
        
        return {
            "analysis_type": analysis_type,
            "files_analyzed": len(results),
            "results": results,
            "message": f"Successfully analyzed {len(results)} file(s) using {analysis_type} analysis"
        }
        
    except Exception as e:
        agent_context.logger.error(f"Error analyzing document: {e}")
        return {
            "error": f"Analysis failed: {str(e)}",
            "message": "Please try again with a different file or analysis type"
        }


async def main():
    print("Document Analyzer Agent started - analyzes file content directly from messages")
    await session.process_events()


if __name__ == "__main__":
    asyncio.run(main()) 