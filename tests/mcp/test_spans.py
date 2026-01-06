"""Tests for MCP span data classes."""

import pytest

from intercept.mcp.spans import (
    MCPSpanData,
    MCPToolSpanData,
    MCPResourceSpanData,
    MCPPromptSpanData,
)


class TestMCPSpanData:
    """Tests for MCPSpanData base class."""
    
    def test_create_with_required_fields(self):
        """Verify span data can be created with required fields."""
        data = MCPSpanData(server_name="test-server")
        
        assert data.server_name == "test-server"
        assert data.server_version is None
        assert data.transport is None
        assert data.operation_type is None
    
    def test_create_with_all_fields(self):
        """Verify span data can be created with all fields."""
        data = MCPSpanData(
            server_name="test-server",
            server_version="1.0.0",
            transport="stdio",
            operation_type="tools/call",
            request_id="req-123",
            error_code="ERROR",
            error_message="Something went wrong",
        )
        
        assert data.server_name == "test-server"
        assert data.server_version == "1.0.0"
        assert data.transport == "stdio"
        assert data.operation_type == "tools/call"
        assert data.request_id == "req-123"
        assert data.error_code == "ERROR"
        assert data.error_message == "Something went wrong"


class TestMCPToolSpanData:
    """Tests for MCPToolSpanData class."""
    
    def test_create_tool_span_data(self):
        """Verify tool span data can be created."""
        data = MCPToolSpanData(
            server_name="api-server",
            tool_name="search",
            tool_arguments={"query": "test"},
        )
        
        assert data.server_name == "api-server"
        assert data.tool_name == "search"
        assert data.tool_arguments == {"query": "test"}
        assert data.tool_result is None
    
    def test_tool_span_data_with_result(self):
        """Verify tool span data can include result."""
        data = MCPToolSpanData(
            server_name="api-server",
            tool_name="search",
            tool_result=["result1", "result2"],
            tool_result_type="list",
        )
        
        assert data.tool_result == ["result1", "result2"]
        assert data.tool_result_type == "list"


class TestMCPResourceSpanData:
    """Tests for MCPResourceSpanData class."""
    
    def test_create_resource_span_data(self):
        """Verify resource span data can be created."""
        data = MCPResourceSpanData(
            server_name="file-server",
            resource_uri="file:///data/config.json",
        )
        
        assert data.server_name == "file-server"
        assert data.resource_uri == "file:///data/config.json"
        assert data.resource_mime_type is None
    
    def test_resource_span_data_with_all_fields(self):
        """Verify resource span data can include all fields."""
        data = MCPResourceSpanData(
            server_name="file-server",
            resource_uri="file:///data/config.json",
            resource_name="config.json",
            resource_mime_type="application/json",
            resource_size_bytes=1024,
            resource_cache_hit=True,
        )
        
        assert data.resource_name == "config.json"
        assert data.resource_mime_type == "application/json"
        assert data.resource_size_bytes == 1024
        assert data.resource_cache_hit is True


class TestMCPPromptSpanData:
    """Tests for MCPPromptSpanData class."""
    
    def test_create_prompt_span_data(self):
        """Verify prompt span data can be created."""
        data = MCPPromptSpanData(
            server_name="prompt-server",
            prompt_name="summarize",
        )
        
        assert data.server_name == "prompt-server"
        assert data.prompt_name == "summarize"
        assert data.prompt_arguments is None
    
    def test_prompt_span_data_with_arguments(self):
        """Verify prompt span data can include arguments."""
        data = MCPPromptSpanData(
            server_name="prompt-server",
            prompt_name="summarize",
            prompt_arguments={"max_length": "100"},
            prompt_description="Summarize text",
        )
        
        assert data.prompt_arguments == {"max_length": "100"}
        assert data.prompt_description == "Summarize text"
