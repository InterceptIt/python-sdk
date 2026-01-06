"""Tests for MCP decorators."""

import pytest
from unittest.mock import MagicMock, patch, AsyncMock
import asyncio

from intercept.mcp import mcp_tool, mcp_resource, mcp_prompt
from intercept.mcp.attributes import MCPAttributes, MCPOperationType
from intercept.types.enums import SpanType


class TestMCPToolDecorator:
    """Tests for @mcp_tool decorator."""
    
    def test_sync_tool_creates_span(self):
        """Verify decorator creates span for sync function."""
        mock_tracer = MagicMock()
        mock_span = MagicMock()
        mock_tracer.span.return_value.__enter__ = MagicMock(return_value=mock_span)
        mock_tracer.span.return_value.__exit__ = MagicMock(return_value=False)
        
        @mcp_tool(name="test_tool", server_name="test-server", tracer=mock_tracer)
        def my_tool(arg: str) -> str:
            return f"result: {arg}"
        
        result = my_tool(arg="input")
        
        assert result == "result: input"
        mock_tracer.span.assert_called_once()
        call_kwargs = mock_tracer.span.call_args.kwargs
        assert call_kwargs["span_type"] == SpanType.MCP_TOOL
        assert "mcp.tool.test_tool" in call_kwargs["name"]
    
    @pytest.mark.asyncio
    async def test_async_tool_creates_span(self):
        """Verify decorator creates span for async function."""
        mock_tracer = MagicMock()
        mock_span = MagicMock()
        mock_tracer.span.return_value.__enter__ = MagicMock(return_value=mock_span)
        mock_tracer.span.return_value.__exit__ = MagicMock(return_value=False)
        
        @mcp_tool(name="async_tool", server_name="test-server", tracer=mock_tracer)
        async def my_async_tool(query: str) -> list:
            return [query]
        
        result = await my_async_tool(query="test")
        
        assert result == ["test"]
        mock_tracer.span.assert_called_once()
    
    def test_captures_arguments(self):
        """Verify arguments are captured in span metadata."""
        mock_tracer = MagicMock()
        mock_span = MagicMock()
        mock_tracer.span.return_value.__enter__ = MagicMock(return_value=mock_span)
        mock_tracer.span.return_value.__exit__ = MagicMock(return_value=False)
        
        @mcp_tool(name="search", capture_arguments=True, tracer=mock_tracer)
        def search(query: str, limit: int = 10) -> list:
            return []
        
        search(query="test", limit=5)
        
        call_kwargs = mock_tracer.span.call_args.kwargs
        metadata = call_kwargs.get("metadata", {})
        assert MCPAttributes.TOOL_ARGUMENTS in metadata
    
    def test_handles_errors(self):
        """Verify errors are captured and re-raised."""
        mock_tracer = MagicMock()
        mock_span = MagicMock()
        mock_tracer.span.return_value.__enter__ = MagicMock(return_value=mock_span)
        mock_tracer.span.return_value.__exit__ = MagicMock(return_value=False)
        
        @mcp_tool(name="failing_tool", tracer=mock_tracer)
        def failing_tool() -> None:
            raise ValueError("Test error")
        
        with pytest.raises(ValueError, match="Test error"):
            failing_tool()
        
        mock_span.set_error.assert_called_once()


class TestMCPResourceDecorator:
    """Tests for @mcp_resource decorator."""
    
    def test_sync_resource_creates_span(self):
        """Verify decorator creates span for sync function."""
        mock_tracer = MagicMock()
        mock_span = MagicMock()
        mock_tracer.span.return_value.__enter__ = MagicMock(return_value=mock_span)
        mock_tracer.span.return_value.__exit__ = MagicMock(return_value=False)
        
        @mcp_resource(uri="file:///test.txt", server_name="file-server", tracer=mock_tracer)
        def read_file() -> str:
            return "file content"
        
        result = read_file()
        
        assert result == "file content"
        mock_tracer.span.assert_called_once()
        call_kwargs = mock_tracer.span.call_args.kwargs
        assert call_kwargs["span_type"] == SpanType.MCP_RESOURCE
    
    def test_captures_size_for_string_result(self):
        """Verify size is captured for string results."""
        mock_tracer = MagicMock()
        mock_span = MagicMock()
        mock_tracer.span.return_value.__enter__ = MagicMock(return_value=mock_span)
        mock_tracer.span.return_value.__exit__ = MagicMock(return_value=False)
        
        @mcp_resource(uri="file:///test.txt", tracer=mock_tracer)
        def read_file() -> str:
            return "test content"
        
        read_file()
        
        mock_span.set_metadata.assert_called_with(
            MCPAttributes.RESOURCE_SIZE_BYTES, 
            len("test content".encode())
        )


class TestMCPPromptDecorator:
    """Tests for @mcp_prompt decorator."""
    
    def test_sync_prompt_creates_span(self):
        """Verify decorator creates span for sync function."""
        mock_tracer = MagicMock()
        mock_span = MagicMock()
        mock_tracer.span.return_value.__enter__ = MagicMock(return_value=mock_span)
        mock_tracer.span.return_value.__exit__ = MagicMock(return_value=False)
        
        @mcp_prompt(name="summarize", server_name="prompt-server", tracer=mock_tracer)
        def get_prompt(text: str) -> str:
            return f"Summarize: {text}"
        
        result = get_prompt(text="Hello")
        
        assert result == "Summarize: Hello"
        mock_tracer.span.assert_called_once()
        call_kwargs = mock_tracer.span.call_args.kwargs
        assert call_kwargs["span_type"] == SpanType.MCP_PROMPT
        assert "mcp.prompt.summarize" in call_kwargs["name"]
