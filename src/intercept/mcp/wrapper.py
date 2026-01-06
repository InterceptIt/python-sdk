"""MCP Server Wrapper for automatic instrumentation."""

from typing import Any, Callable, Optional, TypeVar, TYPE_CHECKING
from functools import wraps
import json

from ..types.enums import SpanType, SpanStatus
from .attributes import MCPAttributes, MCPOperationType, MCPTransport
from .spans import MCPToolSpanData, MCPResourceSpanData, MCPPromptSpanData

if TYPE_CHECKING:
    from .._tracer import Tracer

T = TypeVar('T')


def _get_default_tracer() -> "Tracer":
    """Get the default tracer instance."""
    from .._tracer import Tracer
    return Tracer.get_instance()


class MCPServerWrapper:
    """
    Wrapper for MCP Server that automatically instruments all operations.
    
    Usage:
        from mcp.server import Server
        from intercept.mcp import MCPServerWrapper
        
        server = Server("my-server")
        wrapped = MCPServerWrapper(server)
        
        # All tool/resource/prompt handlers are now traced
    """
    
    def __init__(
        self,
        server: Any,
        tracer: Optional["Tracer"] = None,
        server_version: Optional[str] = None,
        transport: str = MCPTransport.STDIO,
        capture_results: bool = True,
        capture_arguments: bool = True,
    ):
        """
        Initialize the MCP server wrapper.
        
        Args:
            server: The MCP Server instance to wrap
            tracer: Optional Tracer instance (uses default if not provided)
            server_version: Version string for the server
            transport: Transport type (stdio, sse, websocket)
            capture_results: Whether to capture tool results in spans
            capture_arguments: Whether to capture tool arguments in spans
        """
        self._server = server
        self._tracer = tracer
        self._server_name = getattr(server, 'name', 'unknown')
        self._server_version = server_version
        self._transport = transport
        self._capture_results = capture_results
        self._capture_arguments = capture_arguments
        
        # Wrap the server's handlers
        self._wrap_handlers()
    
    @property
    def tracer(self) -> "Tracer":
        """Get the tracer instance."""
        if self._tracer is None:
            self._tracer = _get_default_tracer()
        return self._tracer
    
    def _wrap_handlers(self) -> None:
        """Wrap all MCP handlers with tracing."""
        # Wrap tool handlers
        if hasattr(self._server, '_tool_handlers'):
            self._wrap_tool_handlers()
        
        # Wrap resource handlers
        if hasattr(self._server, '_resource_handlers'):
            self._wrap_resource_handlers()
        
        # Wrap prompt handlers
        if hasattr(self._server, '_prompt_handlers'):
            self._wrap_prompt_handlers()
    
    def _wrap_tool_handlers(self) -> None:
        """Wrap tool handlers with tracing."""
        original_handlers = self._server._tool_handlers.copy()
        
        for tool_name, handler in original_handlers.items():
            self._server._tool_handlers[tool_name] = self._create_traced_tool_handler(
                tool_name, handler
            )
    
    def _wrap_resource_handlers(self) -> None:
        """Wrap resource handlers with tracing."""
        original_handlers = self._server._resource_handlers.copy()
        
        for resource_uri, handler in original_handlers.items():
            self._server._resource_handlers[resource_uri] = self._create_traced_resource_handler(
                resource_uri, handler
            )
    
    def _wrap_prompt_handlers(self) -> None:
        """Wrap prompt handlers with tracing."""
        original_handlers = self._server._prompt_handlers.copy()
        
        for prompt_name, handler in original_handlers.items():
            self._server._prompt_handlers[prompt_name] = self._create_traced_prompt_handler(
                prompt_name, handler
            )
    
    def _create_traced_tool_handler(
        self, tool_name: str, handler: Callable
    ) -> Callable:
        """Create a traced version of a tool handler."""
        
        @wraps(handler)
        async def traced_handler(*args: Any, **kwargs: Any) -> Any:
            span_data = MCPToolSpanData(
                server_name=self._server_name,
                server_version=self._server_version,
                transport=self._transport,
                operation_type=MCPOperationType.CALL_TOOL,
                tool_name=tool_name,
                tool_arguments=kwargs if self._capture_arguments else None,
            )
            
            attributes = self._build_tool_attributes(span_data)
            
            with self.tracer.span(
                name=f"mcp.tool.{tool_name}",
                span_type=SpanType.MCP_TOOL,
                metadata=attributes,
            ) as span:
                try:
                    result = await handler(*args, **kwargs)
                    
                    if self._capture_results and result is not None:
                        span.set_output(self._serialize_result(result))
                    
                    span.set_status(SpanStatus.SUCCESS)
                    return result
                    
                except Exception as e:
                    span.set_error(e)
                    raise
        
        return traced_handler
    
    def _create_traced_resource_handler(
        self, resource_uri: str, handler: Callable
    ) -> Callable:
        """Create a traced version of a resource handler."""
        
        @wraps(handler)
        async def traced_handler(*args: Any, **kwargs: Any) -> Any:
            span_data = MCPResourceSpanData(
                server_name=self._server_name,
                server_version=self._server_version,
                transport=self._transport,
                operation_type=MCPOperationType.READ_RESOURCE,
                resource_uri=resource_uri,
            )
            
            attributes = self._build_resource_attributes(span_data)
            
            with self.tracer.span(
                name="mcp.resource.read",
                span_type=SpanType.MCP_RESOURCE,
                metadata=attributes,
            ) as span:
                try:
                    result = await handler(*args, **kwargs)
                    
                    # Capture size if result is bytes or string
                    if isinstance(result, (bytes, str)):
                        size = len(result.encode() if isinstance(result, str) else result)
                        span.set_metadata(MCPAttributes.RESOURCE_SIZE_BYTES, size)
                    
                    span.set_status(SpanStatus.SUCCESS)
                    return result
                    
                except Exception as e:
                    span.set_error(e)
                    raise
        
        return traced_handler
    
    def _create_traced_prompt_handler(
        self, prompt_name: str, handler: Callable
    ) -> Callable:
        """Create a traced version of a prompt handler."""
        
        @wraps(handler)
        async def traced_handler(*args: Any, **kwargs: Any) -> Any:
            span_data = MCPPromptSpanData(
                server_name=self._server_name,
                server_version=self._server_version,
                transport=self._transport,
                operation_type=MCPOperationType.GET_PROMPT,
                prompt_name=prompt_name,
                prompt_arguments=kwargs if self._capture_arguments else None,
            )
            
            attributes = self._build_prompt_attributes(span_data)
            
            with self.tracer.span(
                name=f"mcp.prompt.{prompt_name}",
                span_type=SpanType.MCP_PROMPT,
                metadata=attributes,
            ) as span:
                try:
                    result = await handler(*args, **kwargs)
                    span.set_status(SpanStatus.SUCCESS)
                    return result
                    
                except Exception as e:
                    span.set_error(e)
                    raise
        
        return traced_handler
    
    def _build_tool_attributes(self, data: MCPToolSpanData) -> dict:
        """Build attributes dict for a tool span."""
        attrs = {
            MCPAttributes.SERVER_NAME: data.server_name,
            MCPAttributes.OPERATION_TYPE: data.operation_type,
            MCPAttributes.TOOL_NAME: data.tool_name,
        }
        
        if data.server_version:
            attrs[MCPAttributes.SERVER_VERSION] = data.server_version
        if data.transport:
            attrs[MCPAttributes.SERVER_TRANSPORT] = data.transport
        if data.tool_arguments:
            attrs[MCPAttributes.TOOL_ARGUMENTS] = json.dumps(data.tool_arguments, default=str)
        
        return attrs
    
    def _build_resource_attributes(self, data: MCPResourceSpanData) -> dict:
        """Build attributes dict for a resource span."""
        attrs = {
            MCPAttributes.SERVER_NAME: data.server_name,
            MCPAttributes.OPERATION_TYPE: data.operation_type,
            MCPAttributes.RESOURCE_URI: data.resource_uri,
        }
        
        if data.server_version:
            attrs[MCPAttributes.SERVER_VERSION] = data.server_version
        if data.transport:
            attrs[MCPAttributes.SERVER_TRANSPORT] = data.transport
        if data.resource_name:
            attrs[MCPAttributes.RESOURCE_NAME] = data.resource_name
        if data.resource_mime_type:
            attrs[MCPAttributes.RESOURCE_MIME_TYPE] = data.resource_mime_type
        
        return attrs
    
    def _build_prompt_attributes(self, data: MCPPromptSpanData) -> dict:
        """Build attributes dict for a prompt span."""
        attrs = {
            MCPAttributes.SERVER_NAME: data.server_name,
            MCPAttributes.OPERATION_TYPE: data.operation_type,
            MCPAttributes.PROMPT_NAME: data.prompt_name,
        }
        
        if data.server_version:
            attrs[MCPAttributes.SERVER_VERSION] = data.server_version
        if data.transport:
            attrs[MCPAttributes.SERVER_TRANSPORT] = data.transport
        if data.prompt_arguments:
            attrs[MCPAttributes.PROMPT_ARGUMENTS] = json.dumps(data.prompt_arguments)
        if data.prompt_description:
            attrs[MCPAttributes.PROMPT_DESCRIPTION] = data.prompt_description
        
        return attrs
    
    def _serialize_result(self, result: Any) -> str:
        """Serialize a result to JSON string."""
        try:
            return json.dumps(result, default=str)
        except (TypeError, ValueError):
            return str(result)
    
    @property
    def server(self) -> Any:
        """Access the underlying MCP server."""
        return self._server
    
    def __getattr__(self, name: str) -> Any:
        """Proxy attribute access to the underlying server."""
        return getattr(self._server, name)
