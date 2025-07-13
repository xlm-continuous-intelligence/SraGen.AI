import hashlib
import hmac
import json
from typing import Any

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import BaseMessage
from langchain_ollama import ChatOllama


def attach_files_to_message(message: str, files: list[dict[str, Any]]):
    if not files:
        return message
    
    # Format files with content for easy agent access
    files_content_section = "\n\n=== UPLOADED FILES ===\n"
    
    for i, file in enumerate(files, 1):
        file_name = file.get('original_name', 'Unknown')
        file_type = file.get('mimetype', 'Unknown')
        file_id = file.get('id', 'Unknown')
        extracted_content = file.get('extracted_content')
        
        files_content_section += f"\n--- FILE {i}: {file_name} ---\n"
        files_content_section += f"File ID: {file_id}\n"
        files_content_section += f"Type: {file_type}\n"
        
        if extracted_content:
            files_content_section += f"Content:\n{extracted_content}\n"
        else:
            files_content_section += "Content: No text content extracted from this file\n"
        
        files_content_section += f"--- END FILE {i} ---\n"
    
    files_content_section += "\n=== END UPLOADED FILES ===\n"
    
    # Also include metadata for backward compatibility
    files_metadata_section = f"\n\nFILES METADATA:\n{json.dumps(files, indent=2)}"
    
    formatted_message = f"{message}{files_content_section}{files_metadata_section}"
    return formatted_message


def bind_tools_safely(model: BaseChatModel, tools: list[dict[str, Any]], **kwargs):
    if isinstance(model, ChatOllama):
        return model.bind_tools(tools, **kwargs)
    return model.bind_tools(tools, parallel_tool_calls=False, **kwargs)


def filter_and_order_by_ids(ids: list[Any], items: list[dict[str, Any]]) -> list[dict[str, Any]]:
    item_map = {item["id"]: item for item in items}
    return [item_map[i] for i in ids if i in item_map]


def remove_last_underscore_segment(s: str) -> str:
    return s.rsplit('_', 1)[0] if '_' in s else s


def generate_hmac(secret_key: str, message: str) -> str:
    return hmac.new(secret_key.encode(), message.encode(), hashlib.sha256).hexdigest()


def combine_messages(messages: list[BaseMessage]) -> str:
    return "\n".join([msg.content for msg in messages])
