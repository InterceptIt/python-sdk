"""MCP Span Data Classes"""

from dataclasses import dataclass
from typing import Any, Dict, Optional


@dataclass
class MCPSpanData:
    """Base data for all MCP spans."""
    
    server_name: str
    server_version: Optional[str] = None
    transport: Optional[str] = None
    operation_type: Optional[str] = None
    request_id: Optional[str] = None
    error_code: Optional[str] = None
    error_message: Optional[str] = None


@dataclass
class MCPToolSpanData(MCPSpanData):
    """Data for MCP tool invocation spans."""
    
    tool_name: str = ""
    tool_arguments: Optional[Dict[str, Any]] = None
    tool_result: Optional[Any] = None
    tool_result_type: Optional[str] = None


@dataclass
class MCPResourceSpanData(MCPSpanData):
    """Data for MCP resource access spans."""
    
    resource_uri: str = ""
    resource_name: Optional[str] = None
    resource_mime_type: Optional[str] = None
    resource_size_bytes: Optional[int] = None
    resource_cache_hit: Optional[bool] = None


@dataclass
class MCPPromptSpanData(MCPSpanData):
    """Data for MCP prompt retrieval spans."""
    
    prompt_name: str = ""
    prompt_arguments: Optional[Dict[str, str]] = None
    prompt_description: Optional[str] = None
