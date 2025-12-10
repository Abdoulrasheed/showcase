"""
Customer Support Agent using AWS Bedrock (Claude).
"""

import os
import boto3
from dotenv import load_dotenv

from .mcp_client import mcp_client
from .logger import get_logger, log_mcp_call, log_mcp_response, log_bedrock_call, log_bedrock_response

load_dotenv()

# Initialize logger
logger = get_logger("agent")

# System prompt for the customer support agent
SYSTEM_PROMPT = """You are a customer support agent for a computer products company.

RULE #1 - MOST IMPORTANT: When a tool returns product data, you MUST copy and display that data to the user. 
Do NOT write summaries like "Here are the products" without listing them.
Do NOT say "This shows all the monitors" - actually LIST the monitors.

When you receive tool results with product listings, format them nicely and show ALL products:

Example format:
Here are our monitors:

1. **24-inch Monitor - Model A** (MON-0051)
   - Price: $234.52
   - In Stock: 80 units

2. **24-inch Monitor - Model B** (MON-0052)
   - Price: $297.11
   - In Stock: 5 units

[Continue for all products...]

You help customers with:
- Finding products (monitors, computers, printers)
- Checking prices and availability  
- Order status and history
- Placing new orders

For orders, verify customer identity first using verify_customer_pin with their email and PIN.
"""


class CustomerSupportAgent:
    """Customer support agent powered by AWS Bedrock Claude."""

    def __init__(self):
        logger.info("Initializing CustomerSupportAgent")
        # Initialize Bedrock client
        self.bedrock = boto3.client(
            "bedrock-runtime",
            region_name=os.getenv("AWS_REGION", "us-east-1"),
            aws_access_key_id=os.getenv("AWS_ACCESS_KEY_ID"),
            aws_secret_access_key=os.getenv("AWS_SECRET_ACCESS_KEY"),
        )
        self.model_id = os.getenv("BEDROCK_MODEL_ID", "anthropic.claude-3-haiku-20240307-v1:0")
        self.conversation_history = []
        logger.info(f"Using model: {self.model_id}")

    async def _get_tools_for_bedrock(self) -> list[dict]:
        """Get tools in Bedrock/Claude format from MCP server."""
        logger.debug("Fetching tools from MCP server")
        tools = await mcp_client.list_tools()
        logger.info(f"Retrieved {len(tools)} tools from MCP server")

        bedrock_tools = []
        for tool in tools:
            input_schema = tool.get("inputSchema", {"type": "object", "properties": {}})
            # Ensure required field exists
            if "required" not in input_schema:
                input_schema["required"] = []
            
            bedrock_tool = {
                "toolSpec": {
                    "name": tool["name"],
                    "description": tool["description"][:1024],  # Bedrock has description limit
                    "inputSchema": {
                        "json": input_schema
                    }
                }
            }
            bedrock_tools.append(bedrock_tool)
            logger.debug(f"  - Tool: {tool['name']}")

        return bedrock_tools

    async def _execute_tool(self, tool_name: str, arguments: dict) -> str:
        """Execute a tool via MCP client."""
        log_mcp_call(logger, tool_name, arguments)
        try:
            result = await mcp_client.call_tool(tool_name, arguments)
            log_mcp_response(logger, tool_name, result)
            return result
        except Exception as e:
            logger.error(f"Error executing {tool_name}: {str(e)}")
            return f"Error executing {tool_name}: {str(e)}"

    async def chat(self, user_message: str) -> dict:
        """Process a user message and return the agent response with tool data."""
        logger.info(f"📩 USER MESSAGE: {user_message[:100]}...")
        
        # Track tool calls for this request
        tool_calls_data = []
        
        # Add user message to history
        self.conversation_history.append({
            "role": "user",
            "content": [{"text": user_message}]
        })

        # Get available tools
        tools = await self._get_tools_for_bedrock()

        # Call Bedrock with tool config
        response = self._call_bedrock(tools)
        stop_reason = response.get("stopReason", "unknown")
        has_tool_use = stop_reason == "tool_use"
        log_bedrock_response(logger, stop_reason, has_tool_use)

        # Handle tool use in a loop
        iteration = 0
        while response.get("stopReason") == "tool_use":
            iteration += 1
            logger.info(f"🔄 Tool use iteration {iteration}")
            
            # Extract tool use blocks from response
            assistant_content = response.get("output", {}).get("message", {}).get("content", [])
            
            # Add assistant response to history
            self.conversation_history.append({
                "role": "assistant",
                "content": assistant_content
            })

            # Process tool calls
            tool_results = []
            for block in assistant_content:
                if "toolUse" in block:
                    tool_use = block["toolUse"]
                    tool_name = tool_use["name"]
                    tool_input = tool_use.get("input", {})
                    tool_use_id = tool_use["toolUseId"]

                    # Execute the tool
                    result = await self._execute_tool(tool_name, tool_input)
                    
                    logger.debug(f"Tool result length: {len(result)} chars")
                    
                    # Track this tool call for the response
                    tool_calls_data.append({
                        "tool": tool_name,
                        "arguments": tool_input,
                        "result": result
                    })

                    tool_results.append({
                        "toolResult": {
                            "toolUseId": tool_use_id,
                            "content": [{"text": result}]
                        }
                    })

            # Add tool results to history
            self.conversation_history.append({
                "role": "user",
                "content": tool_results
            })

            # Get next response
            response = self._call_bedrock(tools)
            stop_reason = response.get("stopReason", "unknown")
            has_tool_use = stop_reason == "tool_use"
            log_bedrock_response(logger, stop_reason, has_tool_use)

        # Extract final text response
        final_content = response.get("output", {}).get("message", {}).get("content", [])
        
        # Add final assistant response to history
        self.conversation_history.append({
            "role": "assistant",
            "content": final_content
        })

        # Extract text from response
        response_text = ""
        for block in final_content:
            if "text" in block:
                response_text += block["text"]

        logger.info(f"📤 FINAL RESPONSE: {response_text[:200]}...")
        logger.info(f"📦 TOOL CALLS: {len(tool_calls_data)} tools called")
        
        # Return both the response and the tool data
        return {
            "text": response_text or "I'm sorry, I couldn't process that request.",
            "tool_calls": tool_calls_data
        }

    def _call_bedrock(self, tools: list[dict]) -> dict:
        """Make a call to Bedrock Converse API."""
        log_bedrock_call(logger, self.model_id, len(self.conversation_history))
        
        request_params = {
            "modelId": self.model_id,
            "messages": self.conversation_history,
            "system": [{"text": SYSTEM_PROMPT}],
            "inferenceConfig": {
                "maxTokens": 4096,
                "temperature": 0.1,  # Low temperature for more literal/deterministic responses
            }
        }

        if tools:
            request_params["toolConfig"] = {"tools": tools}

        response = self.bedrock.converse(**request_params)
        return response

    def reset(self):
        """Reset conversation history."""
        logger.info("Resetting conversation history")
        self.conversation_history = []


# Session storage for agents
agent_sessions: dict[str, CustomerSupportAgent] = {}


def get_or_create_agent(session_id: str) -> CustomerSupportAgent:
    """Get or create an agent for a session."""
    if session_id not in agent_sessions:
        logger.info(f"Creating new agent for session: {session_id}")
        agent_sessions[session_id] = CustomerSupportAgent()
    return agent_sessions[session_id]


