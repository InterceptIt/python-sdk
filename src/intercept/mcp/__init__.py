"""
Intercept MCP Tracing Module

Provides automatic instrumentation for MCP (Model Context Protocol) servers.
"""

from .attributes import MCPAttributes, MCPOperationType, MCPTransport
from .spans import MCPSpanData, MCPToolSpanData, MCPResourceSpanData, MCPPromptSpanData
from .decorators import mcp_tool, mcp_resource, mcp_prompt
from .wrapper import MCPServerWrapper

__all__ = [
    # Main wrapper
    "MCPServerWrapper",
    
    # Decorators
    "mcp_tool",
    "mcp_resource", 
    "mcp_prompt",
    
    # Attributes
    "MCPAttributes",
    "MCPOperationType",
    "MCPTransport",
    
    # Span data classes
    "MCPSpanData",
    "MCPToolSpanData",
    "MCPResourceSpanData",
    "MCPPromptSpanData",
]
