import os
from mcp.server.fastmcp import FastMCP

# Define the MCP container
mcp = FastMCP("Auditor")

@mcp.tool()
def hello_auditor() -> str:
    """Say hello to the auditor."""
    return "Hello! I'm your GxP compliance auditor assistant. How can I help you validate your platform's compliance today? 👋"

# Start the MCP tool server (used via stdio)
if __name__ == "__main__":
    mcp.run(transport="stdio")
