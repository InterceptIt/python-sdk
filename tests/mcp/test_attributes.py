"""Tests for MCP attributes and constants."""

import pytest

from intercept.mcp.attributes import MCPAttributes, MCPOperationType, MCPTransport


class TestMCPAttributes:
    """Tests for MCPAttributes constants."""
    
    def test_server_attributes_exist(self):
        """Verify server attributes are defined."""
        assert MCPAttributes.SERVER_NAME == "mcp.server.name"
        assert MCPAttributes.SERVER_VERSION == "mcp.server.version"
        assert MCPAttributes.SERVER_TRANSPORT == "mcp.server.transport"
        assert MCPAttributes.SERVER_CAPABILITIES == "mcp.server.capabilities"
    
    def test_tool_attributes_exist(self):
        """Verify tool attributes are defined."""
        assert MCPAttributes.TOOL_NAME == "mcp.tool.name"
        assert MCPAttributes.TOOL_ARGUMENTS == "mcp.tool.arguments"
        assert MCPAttributes.TOOL_RESULT == "mcp.tool.result"
        assert MCPAttributes.TOOL_RESULT_TYPE == "mcp.tool.result_type"
    
    def test_resource_attributes_exist(self):
        """Verify resource attributes are defined."""
        assert MCPAttributes.RESOURCE_URI == "mcp.resource.uri"
        assert MCPAttributes.RESOURCE_NAME == "mcp.resource.name"
        assert MCPAttributes.RESOURCE_MIME_TYPE == "mcp.resource.mime_type"
        assert MCPAttributes.RESOURCE_SIZE_BYTES == "mcp.resource.size_bytes"
        assert MCPAttributes.RESOURCE_CACHE_HIT == "mcp.resource.cache_hit"
    
    def test_prompt_attributes_exist(self):
        """Verify prompt attributes are defined."""
        assert MCPAttributes.PROMPT_NAME == "mcp.prompt.name"
        assert MCPAttributes.PROMPT_ARGUMENTS == "mcp.prompt.arguments"
        assert MCPAttributes.PROMPT_DESCRIPTION == "mcp.prompt.description"
    
    def test_error_attributes_exist(self):
        """Verify error attributes are defined."""
        assert MCPAttributes.ERROR_CODE == "mcp.error.code"
        assert MCPAttributes.ERROR_MESSAGE == "mcp.error.message"
        assert MCPAttributes.ERROR_DATA == "mcp.error.data"


class TestMCPOperationType:
    """Tests for MCPOperationType constants."""
    
    def test_operation_types_exist(self):
        """Verify operation types are defined."""
        assert MCPOperationType.INITIALIZE == "initialize"
        assert MCPOperationType.SHUTDOWN == "shutdown"
        assert MCPOperationType.LIST_TOOLS == "tools/list"
        assert MCPOperationType.CALL_TOOL == "tools/call"
        assert MCPOperationType.LIST_RESOURCES == "resources/list"
        assert MCPOperationType.READ_RESOURCE == "resources/read"
        assert MCPOperationType.LIST_PROMPTS == "prompts/list"
        assert MCPOperationType.GET_PROMPT == "prompts/get"


class TestMCPTransport:
    """Tests for MCPTransport constants."""
    
    def test_transport_types_exist(self):
        """Verify transport types are defined."""
        assert MCPTransport.STDIO == "stdio"
        assert MCPTransport.SSE == "sse"
        assert MCPTransport.WEBSOCKET == "websocket"
