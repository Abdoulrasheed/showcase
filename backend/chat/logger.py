"""
Custom logging utility for the customer support chatbot.
Provides structured logging with colors for different log levels.
"""
import logging
import sys
from datetime import datetime
from typing import Any

# ANSI color codes
COLORS = {
    "DEBUG": "\033[36m",     # Cyan
    "INFO": "\033[32m",      # Green
    "WARNING": "\033[33m",   # Yellow
    "ERROR": "\033[31m",     # Red
    "CRITICAL": "\033[35m",  # Magenta
    "RESET": "\033[0m",      # Reset
    "BOLD": "\033[1m",       # Bold
    "DIM": "\033[2m",        # Dim
}


class ColoredFormatter(logging.Formatter):
    """Custom formatter with colors and structured output."""
    
    def format(self, record: logging.LogRecord) -> str:
        # Get color for log level
        color = COLORS.get(record.levelname, COLORS["RESET"])
        reset = COLORS["RESET"]
        bold = COLORS["BOLD"]
        dim = COLORS["DIM"]
        
        # Format timestamp
        timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
        
        # Build the log message
        level = f"{color}{bold}{record.levelname:8}{reset}"
        name = f"{dim}{record.name}{reset}"
        message = record.getMessage()
        
        return f"{dim}{timestamp}{reset} | {level} | {name} | {message}"


def get_logger(name: str) -> logging.Logger:
    """Get a configured logger instance."""
    logger = logging.getLogger(name)
    
    # Only configure if not already configured
    if not logger.handlers:
        logger.setLevel(logging.DEBUG)
        
        # Console handler
        handler = logging.StreamHandler(sys.stdout)
        handler.setLevel(logging.DEBUG)
        handler.setFormatter(ColoredFormatter())
        
        logger.addHandler(handler)
    
    return logger


def log_mcp_call(logger: logging.Logger, tool_name: str, arguments: dict) -> None:
    """Log an MCP tool call."""
    logger.info(f"🔧 MCP CALL: {tool_name}")
    logger.debug(f"   Arguments: {arguments}")


def log_mcp_response(logger: logging.Logger, tool_name: str, response: Any) -> None:
    """Log an MCP tool response."""
    response_str = str(response)
    if len(response_str) > 500:
        response_str = response_str[:500] + "... (truncated)"
    logger.info(f"📥 MCP RESPONSE: {tool_name}")
    logger.debug(f"   Response: {response_str}")


def log_bedrock_call(logger: logging.Logger, model_id: str, message_count: int) -> None:
    """Log a Bedrock API call."""
    logger.info(f"🤖 BEDROCK CALL: {model_id} (messages: {message_count})")


def log_bedrock_response(logger: logging.Logger, stop_reason: str, has_tool_use: bool) -> None:
    """Log a Bedrock API response."""
    logger.info(f"📤 BEDROCK RESPONSE: stop_reason={stop_reason}, tool_use={has_tool_use}")
