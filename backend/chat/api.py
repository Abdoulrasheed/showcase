"""
Django Ninja API for the customer support chatbot.
"""

from ninja import NinjaAPI, Schema
from typing import Optional, Any
import uuid

from .agent import get_or_create_agent
from .data_parser import process_tool_calls

api = NinjaAPI(
    title="Customer Support Chatbot API",
    description="API for the AI-powered customer support chatbot",
    version="1.0.0",
)


class ChatRequest(Schema):
    message: str
    session_id: Optional[str] = None


class ChatResponse(Schema):
    response: str
    session_id: str
    tool_data: Optional[list[dict[str, Any]]] = None


class HealthResponse(Schema):
    status: str
    version: str


@api.get("/health", response=HealthResponse)
def health_check(request):
    """Health check endpoint."""
    return {"status": "healthy", "version": "1.0.0"}


@api.post("/chat", response=ChatResponse)
async def chat(request, data: ChatRequest):
    """
    Send a message to the customer support chatbot.

    - **message**: The user's message
    - **session_id**: Optional session ID for conversation continuity
    
    Returns:
    - **response**: The agent's text response
    - **session_id**: Session ID for conversation continuity
    - **tool_data**: Parsed structured data from any tool calls made
    """
    # Generate or use existing session ID
    session_id = data.session_id or str(uuid.uuid4())

    # Get agent for this session
    agent = get_or_create_agent(session_id)

    # Process the message - now returns dict with text and tool_calls
    result = await agent.chat(data.message)
    
    # Parse tool calls into structured data for frontend
    tool_data = None
    if result.get("tool_calls"):
        tool_data = process_tool_calls(result["tool_calls"])

    return ChatResponse(
        response=result["text"], 
        session_id=session_id,
        tool_data=tool_data
    )


@api.post("/reset")
def reset_session(request, session_id: str):
    """Reset a chat session."""
    agent = get_or_create_agent(session_id)
    agent.reset()
    return {"status": "session reset", "session_id": session_id}
