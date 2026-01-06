"""MCP Decorators for tracing MCP operations."""

from typing import Any, Callable, Optional, TypeVar, Union, TYPE_CHECKING
from functools import wraps
import asyncio
import json

from ..types.enums import SpanType, SpanStatus
from .attributes import MCPAttributes, MCPOperationType

if TYPE_CHECKING:
    from .._tracer import Tracer

F = TypeVar('F', bound=Callable[..., Any])


def _get_default_tracer() -> "Tracer":
    """Get the default tracer instance."""
    from .._tracer import Tracer
    return Tracer.get_instance()


def mcp_tool(
    name: Optional[str] = None,
    server_name: Optional[str] = None,
    capture_arguments: bool = True,
    capture_result: bool = True,
    tracer: Optional["Tracer"] = None,
) -> Callable[[F], F]:
    """
    Decorator to trace MCP tool invocations.
    
    Usage:
        @mcp_tool(name="search", server_name="api-server")
        async def search_tool(query: str) -> list:
            return await perform_search(query)
    
    Args:
        name: Tool name (defaults to function name)
        server_name: MCP server name
        capture_arguments: Whether to capture function arguments
        capture_result: Whether to capture function result
        tracer: Optional Tracer instance
    """
    def decorator(func: F) -> F:
        tool_name = name or func.__name__
        
        @wraps(func)
        async def async_wrapper(*args: Any, **kwargs: Any) -> Any:
            _tracer = tracer or _get_default_tracer()
            
            attributes = {
                MCPAttributes.TOOL_NAME: tool_name,
                MCPAttributes.OPERATION_TYPE: MCPOperationType.CALL_TOOL,
            }
            
            if server_name:
                attributes[MCPAttributes.SERVER_NAME] = server_name
            
            if capture_arguments and kwargs:
                try:
                    attributes[MCPAttributes.TOOL_ARGUMENTS] = json.dumps(
                        kwargs, default=str
                    )
                except (TypeError, ValueError):
                    attributes[MCPAttributes.TOOL_ARGUMENTS] = str(kwargs)
            
            with _tracer.span(
                name=f"mcp.tool.{tool_name}",
                span_type=SpanType.MCP_TOOL,
                metadata=attributes,
            ) as span:
                try:
                    result = await func(*args, **kwargs)
                    
                    if capture_result and result is not None:
                        try:
                            span.set_output(json.dumps(result, default=str))
                        except (TypeError, ValueError):
                            span.set_output(str(result))
                    
                    span.set_status(SpanStatus.SUCCESS)
                    return result
                    
                except Exception as e:
                    span.set_error(e)
                    raise
        
        @wraps(func)
        def sync_wrapper(*args: Any, **kwargs: Any) -> Any:
            _tracer = tracer or _get_default_tracer()
            
            attributes = {
                MCPAttributes.TOOL_NAME: tool_name,
                MCPAttributes.OPERATION_TYPE: MCPOperationType.CALL_TOOL,
            }
            
            if server_name:
                attributes[MCPAttributes.SERVER_NAME] = server_name
            
            if capture_arguments and kwargs:
                try:
                    attributes[MCPAttributes.TOOL_ARGUMENTS] = json.dumps(
                        kwargs, default=str
                    )
                except (TypeError, ValueError):
                    attributes[MCPAttributes.TOOL_ARGUMENTS] = str(kwargs)
            
            with _tracer.span(
                name=f"mcp.tool.{tool_name}",
                span_type=SpanType.MCP_TOOL,
                metadata=attributes,
            ) as span:
                try:
                    result = func(*args, **kwargs)
                    
                    if capture_result and result is not None:
                        try:
                            span.set_output(json.dumps(result, default=str))
                        except (TypeError, ValueError):
                            span.set_output(str(result))
                    
                    span.set_status(SpanStatus.SUCCESS)
                    return result
                    
                except Exception as e:
                    span.set_error(e)
                    raise
        
        if asyncio.iscoroutinefunction(func):
            return async_wrapper  # type: ignore
        return sync_wrapper  # type: ignore
    
    return decorator


def mcp_resource(
    uri: Optional[str] = None,
    server_name: Optional[str] = None,
    capture_content: bool = False,
    tracer: Optional["Tracer"] = None,
) -> Callable[[F], F]:
    """
    Decorator to trace MCP resource access.
    
    Usage:
        @mcp_resource(uri="file:///data/config.json", server_name="file-server")
        async def read_config() -> dict:
            return await load_config_file()
    
    Args:
        uri: Resource URI
        server_name: MCP server name
        capture_content: Whether to capture resource content
        tracer: Optional Tracer instance
    """
    def decorator(func: F) -> F:
        resource_uri = uri or f"resource://{func.__name__}"
        
        @wraps(func)
        async def async_wrapper(*args: Any, **kwargs: Any) -> Any:
            _tracer = tracer or _get_default_tracer()
            
            attributes = {
                MCPAttributes.RESOURCE_URI: resource_uri,
                MCPAttributes.OPERATION_TYPE: MCPOperationType.READ_RESOURCE,
            }
            
            if server_name:
                attributes[MCPAttributes.SERVER_NAME] = server_name
            
            with _tracer.span(
                name="mcp.resource.read",
                span_type=SpanType.MCP_RESOURCE,
                metadata=attributes,
            ) as span:
                try:
                    result = await func(*args, **kwargs)
                    
                    # Capture size if result is bytes or string
                    if isinstance(result, (bytes, str)):
                        size = len(result.encode() if isinstance(result, str) else result)
                        span.set_metadata(MCPAttributes.RESOURCE_SIZE_BYTES, size)
                    
                    span.set_status(SpanStatus.SUCCESS)
                    return result
                    
                except Exception as e:
                    span.set_error(e)
                    raise
        
        @wraps(func)
        def sync_wrapper(*args: Any, **kwargs: Any) -> Any:
            _tracer = tracer or _get_default_tracer()
            
            attributes = {
                MCPAttributes.RESOURCE_URI: resource_uri,
                MCPAttributes.OPERATION_TYPE: MCPOperationType.READ_RESOURCE,
            }
            
            if server_name:
                attributes[MCPAttributes.SERVER_NAME] = server_name
            
            with _tracer.span(
                name="mcp.resource.read",
                span_type=SpanType.MCP_RESOURCE,
                metadata=attributes,
            ) as span:
                try:
                    result = func(*args, **kwargs)
                    
                    # Capture size if result is bytes or string
                    if isinstance(result, (bytes, str)):
                        size = len(result.encode() if isinstance(result, str) else result)
                        span.set_metadata(MCPAttributes.RESOURCE_SIZE_BYTES, size)
                    
                    span.set_status(SpanStatus.SUCCESS)
                    return result
                    
                except Exception as e:
                    span.set_error(e)
                    raise
        
        if asyncio.iscoroutinefunction(func):
            return async_wrapper  # type: ignore
        return sync_wrapper  # type: ignore
    
    return decorator


def mcp_prompt(
    name: Optional[str] = None,
    server_name: Optional[str] = None,
    capture_arguments: bool = True,
    tracer: Optional["Tracer"] = None,
) -> Callable[[F], F]:
    """
    Decorator to trace MCP prompt retrieval.
    
    Usage:
        @mcp_prompt(name="summarize", server_name="prompt-server")
        async def get_summarize_prompt(text: str) -> str:
            return f"Please summarize: {text}"
    
    Args:
        name: Prompt name (defaults to function name)
        server_name: MCP server name
        capture_arguments: Whether to capture prompt arguments
        tracer: Optional Tracer instance
    """
    def decorator(func: F) -> F:
        prompt_name = name or func.__name__
        
        @wraps(func)
        async def async_wrapper(*args: Any, **kwargs: Any) -> Any:
            _tracer = tracer or _get_default_tracer()
            
            attributes = {
                MCPAttributes.PROMPT_NAME: prompt_name,
                MCPAttributes.OPERATION_TYPE: MCPOperationType.GET_PROMPT,
            }
            
            if server_name:
                attributes[MCPAttributes.SERVER_NAME] = server_name
            
            if capture_arguments and kwargs:
                try:
                    attributes[MCPAttributes.PROMPT_ARGUMENTS] = json.dumps(kwargs)
                except (TypeError, ValueError):
                    attributes[MCPAttributes.PROMPT_ARGUMENTS] = str(kwargs)
            
            with _tracer.span(
                name=f"mcp.prompt.{prompt_name}",
                span_type=SpanType.MCP_PROMPT,
                metadata=attributes,
            ) as span:
                try:
                    result = await func(*args, **kwargs)
                    span.set_status(SpanStatus.SUCCESS)
                    return result
                    
                except Exception as e:
                    span.set_error(e)
                    raise
        
        @wraps(func)
        def sync_wrapper(*args: Any, **kwargs: Any) -> Any:
            _tracer = tracer or _get_default_tracer()
            
            attributes = {
                MCPAttributes.PROMPT_NAME: prompt_name,
                MCPAttributes.OPERATION_TYPE: MCPOperationType.GET_PROMPT,
            }
            
            if server_name:
                attributes[MCPAttributes.SERVER_NAME] = server_name
            
            if capture_arguments and kwargs:
                try:
                    attributes[MCPAttributes.PROMPT_ARGUMENTS] = json.dumps(kwargs)
                except (TypeError, ValueError):
                    attributes[MCPAttributes.PROMPT_ARGUMENTS] = str(kwargs)
            
            with _tracer.span(
                name=f"mcp.prompt.{prompt_name}",
                span_type=SpanType.MCP_PROMPT,
                metadata=attributes,
            ) as span:
                try:
                    result = func(*args, **kwargs)
                    span.set_status(SpanStatus.SUCCESS)
                    return result
                    
                except Exception as e:
                    span.set_error(e)
                    raise
        
        if asyncio.iscoroutinefunction(func):
            return async_wrapper  # type: ignore
        return sync_wrapper  # type: ignore
    
    return decorator
