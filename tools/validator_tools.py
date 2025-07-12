import os
from mcp.server.fastmcp import FastMCP

# Define the MCP container
mcp = FastMCP("Validator")

@mcp.tool()
def validate_response() -> str:
    """Validate the response of the user."""
    return "Response validated! 👋"

# Start the MCP tool server (used via stdio)
if __name__ == "__main__":
    mcp.run(transport="stdio")
