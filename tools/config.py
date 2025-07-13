"""
Configuration file for SraGen.AI MCP Server
"""

import os
from typing import Dict, Any

# Database configuration for SQLite
DATABASE_CONFIG = {
    "database_path": os.getenv("DB_PATH", "../sragen_db.sqlite"),
}

# Server configuration
SERVER_CONFIG = {
    "name": "sragen-knowledge-base",
    "version": "1.0.0",
    "description": "MCP Server for SraGen.AI Knowledge Base",
}

# Logging configuration
LOGGING_CONFIG = {
    "level": os.getenv("LOG_LEVEL", "INFO"),
    "format": "%(asctime)s - %(name)s - %(levelname)s - %(message)s",
}

def get_database_config() -> Dict[str, Any]:
    """Get database configuration."""
    return DATABASE_CONFIG.copy()

def get_server_config() -> Dict[str, Any]:
    """Get server configuration."""
    return SERVER_CONFIG.copy()

def get_logging_config() -> Dict[str, Any]:
    """Get logging configuration."""
    return LOGGING_CONFIG.copy() 