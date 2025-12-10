"""
MCP Client for connecting to the company's MCP server.
Handles tool discovery and execution via Streamable HTTP.
"""

import httpx
import os
from dotenv import load_dotenv

from .logger import get_logger

load_dotenv()

# Initialize logger
logger = get_logger("mcp_client")

MCP_SERVER_URL = os.getenv(
    "MCP_SERVER_URL", "https://vipfapwm3x.us-east-1.awsapprunner.com/mcp"
)


class MCPClient:
    """Client for interacting with the MCP server."""

    def __init__(self):
        self.url = MCP_SERVER_URL
        self.headers = {
            "Content-Type": "application/json",
            "Accept": "application/json",
        }
        self._tools_cache = None
        logger.info(f"MCPClient initialized with URL: {self.url}")

    async def _call(self, method: str, params: dict = None) -> dict:
        """Make a JSON-RPC call to the MCP server."""
        payload = {"jsonrpc": "2.0", "method": method, "id": 1}
        if params:
            payload["params"] = params

        logger.debug(f"MCP Request: method={method}, params={params}")

        async with httpx.AsyncClient() as client:
            response = await client.post(
                self.url, json=payload, headers=self.headers, timeout=30.0
            )
            result = response.json()
            
            logger.debug(f"MCP Raw Response: {str(result)[:500]}")

            if "error" in result:
                logger.error(f"MCP Error: {result['error']}")
                raise Exception(f"MCP Error: {result['error']}")

            return result.get("result", {})

    async def list_tools(self) -> list[dict]:
        """Get available tools from the MCP server."""
        if self._tools_cache is None:
            logger.info("Fetching tools from MCP server (first time)")
            result = await self._call("tools/list")
            self._tools_cache = result.get("tools", [])
            logger.info(f"Cached {len(self._tools_cache)} tools")
        return self._tools_cache

    async def call_tool(self, tool_name: str, arguments: dict = None) -> str:
        """Execute a tool on the MCP server."""
        logger.info(f"📞 Calling MCP tool: {tool_name}")
        logger.debug(f"   Arguments: {arguments}")
        
        params = {"name": tool_name}
        if arguments:
            params["arguments"] = arguments

        result = await self._call("tools/call", params)
        
        logger.debug(f"   Raw result type: {type(result)}")
        logger.debug(f"   Raw result: {str(result)[:1000]}")

        # Extract the result string from the response
        if isinstance(result, dict):
            # Handle content array format
            if "content" in result:
                content = result["content"]
                logger.debug(f"   Content array: {content}")
                if isinstance(content, list) and len(content) > 0:
                    extracted = content[0].get("text", str(content))
                    logger.info(f"✅ Tool {tool_name} returned {len(extracted)} chars")
                    logger.debug(f"   Extracted text: {extracted[:500]}...")
                    return extracted
            extracted = result.get("result", str(result))
            logger.info(f"✅ Tool {tool_name} returned {len(extracted)} chars")
            return extracted
        
        logger.info(f"✅ Tool {tool_name} returned string result")
        return str(result)


# Singleton instance
mcp_client = MCPClient()

