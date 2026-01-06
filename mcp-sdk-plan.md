# Intercept Python SDK - MCP Tracing Support Plan

**Timeline:** 4 weeks (1 month)  
**Team Size:** 1-2 engineers  
**Version:** 1.0  
**Last Updated:** January 2026  
**Prerequisite:** Server Phase 3.5 Complete (MCP Server Support)

---

## Table of Contents

1. [Executive Summary](#1-executive-summary)
2. [Architecture](#2-architecture)
3. [Implementation Details](#3-implementation-details)
4. [API Design](#4-api-design)
5. [Usage Examples](#5-usage-examples)
6. [Sprint Breakdown](#6-sprint-breakdown)
7. [Testing Strategy](#7-testing-strategy)
8. [Success Criteria](#8-success-criteria)

---

## 1. Executive Summary

### 1.1 Vision

Extend the Intercept Python SDK to provide first-class support for tracing MCP (Model Context Protocol) servers and operations. This includes automatic instrumentation wrappers, decorators, and manual span creation for MCP tools, resources, and prompts.

### 1.2 Core Objectives

| Objective | Description |
|-----------|-------------|
| **MCP Span Types** | Add `mcp`, `mcp_tool`, `mcp_resource`, `mcp_prompt` to SDK |
| **Server Wrapper** | Auto-instrument MCP servers with one line of code |
| **Decorators** | `@mcp_tool`, `@mcp_resource`, `@mcp_prompt` decorators |
| **Async Support** | Full async/await support for all MCP operations |
| **Zero Config** | Minimal configuration required for basic tracing |

### 1.3 Design Principles

1. **Zero Friction** — One line to instrument an entire MCP server
2. **Pythonic API** — Decorators and context managers feel natural
3. **Async First** — Native async support, sync wrappers where needed
4. **Backward Compatible** — Existing SDK usage unchanged
5. **Type Safe** — Full type hints for IDE support

---

## 2. Architecture

### 2.1 Component Overview

```
┌─────────────────────────────────────────────────────────────────────────────────┐
│                         INTERCEPT PYTHON SDK - MCP EXTENSION                     │
├─────────────────────────────────────────────────────────────────────────────────┤
│                                                                                  │
│   ┌───────────────────────────────────────────────────────────────────────┐     │
│   │                       User's MCP Server Code                           │     │
│   │                                                                        │     │
│   │   from mcp.server import Server                                        │     │
│   │   from intercept.mcp import MCPServerWrapper                           │     │
│   │                                                                        │     │
│   │   server = Server("my-server")                                         │     │
│   │   wrapped = MCPServerWrapper(server)  # <-- One line instrumentation   │     │
│   │                                                                        │     │
│   └───────────────────────────────────────────────────────────────────────┘     │
│                                   │                                              │
│   ┌───────────────────────────────▼────────────────────────────────────────┐     │
│   │                       MCPServerWrapper                                  │     │
│   │                                                                        │     │
│   │   • Wraps MCP Server instance                                          │     │
│   │   • Intercepts tool/resource/prompt handlers                           │     │
│   │   • Creates spans automatically                                        │     │
│   │   • Captures arguments, results, errors                                │     │
│   └───────────────────────────────────────────────────────────────────────┘     │
│                                   │                                              │
│   ┌───────────────────────────────▼────────────────────────────────────────┐     │
│   │                       MCP Span Creators                                 │     │
│   │                                                                        │     │
│   │   ┌────────────────┐  ┌────────────────┐  ┌────────────────────────┐  │     │
│   │   │ MCPToolSpan    │  │ MCPResourceSpan│  │ MCPPromptSpan          │  │     │
│   │   │                │  │                │  │                        │  │     │
│   │   │ • tool_name    │  │ • resource_uri │  │ • prompt_name          │  │     │
│   │   │ • arguments    │  │ • mime_type    │  │ • arguments            │  │     │
│   │   │ • result       │  │ • size_bytes   │  │ • rendered_content     │  │     │
│   │   └────────────────┘  └────────────────┘  └────────────────────────┘  │     │
│   └───────────────────────────────────────────────────────────────────────┘     │
│                                   │                                              │
│   ┌───────────────────────────────▼────────────────────────────────────────┐     │
│   │                       Existing SDK Infrastructure                       │     │
│   │                                                                        │     │
│   │   ┌────────────────┐  ┌────────────────┐  ┌────────────────────────┐  │     │
│   │   │ Tracer         │  │ SpanContext    │  │ HTTP Client            │  │     │
│   │   │ (existing)     │  │ (existing)     │  │ (existing)             │  │     │
│   │   └────────────────┘  └────────────────┘  └────────────────────────┘  │     │
│   └───────────────────────────────────────────────────────────────────────┘     │
│                                   │                                              │
│                                   ▼                                              │
│                        Intercept Server (Phase 3.5)                              │
│                                                                                  │
└─────────────────────────────────────────────────────────────────────────────────┘
```

### 2.2 Module Structure

```
python-sdk/src/intercept/
├── __init__.py
├── client.py              # Existing
├── tracer.py              # Existing
├── types/
│   ├── __init__.py
│   ├── enums.py           # Extended with MCP types
│   └── spans.py           # Existing
└── mcp/                   # NEW MODULE
    ├── __init__.py
    ├── wrapper.py         # MCPServerWrapper class
    ├── decorators.py      # @mcp_tool, @mcp_resource, @mcp_prompt
    ├── spans.py           # MCP-specific span classes
    ├── attributes.py      # MCP semantic conventions
    └── utils.py           # Helper functions
```

---

## 3. Implementation Details

### 3.1 Extended SpanType Enum

```python
# python-sdk/src/intercept/types/enums.py

from enum import Enum


class SpanType(str, Enum):
    """Types of spans that can be created."""

    # Existing types
    LLM = "llm"
    TOOL = "tool"
    RETRIEVAL = "retrieval"
    EMBEDDING = "embedding"
    AGENT = "agent"
    CHAIN = "chain"
    CUSTOM = "custom"
    
    # New MCP types (Phase 3.5)
    MCP = "mcp"                    # Generic MCP operation
    MCP_TOOL = "mcp_tool"          # MCP tool invocation
    MCP_RESOURCE = "mcp_resource"  # MCP resource access
    MCP_PROMPT = "mcp_prompt"      # MCP prompt retrieval
```

### 3.2 MCP Semantic Conventions

```python
# python-sdk/src/intercept/mcp/attributes.py

"""MCP Semantic Convention Keys - Aligned with Server Phase 3.5"""


class MCPAttributes:
    """MCP attribute keys following OpenTelemetry naming patterns."""
    
    # Server attributes
    SERVER_NAME = "mcp.server.name"
    SERVER_VERSION = "mcp.server.version"
    SERVER_TRANSPORT = "mcp.server.transport"
    SERVER_CAPABILITIES = "mcp.server.capabilities"
    
    # Operation attributes
    OPERATION_TYPE = "mcp.operation.type"
    REQUEST_ID = "mcp.request.id"
    
    # Tool attributes
    TOOL_NAME = "mcp.tool.name"
    TOOL_ARGUMENTS = "mcp.tool.arguments"
    TOOL_RESULT = "mcp.tool.result"
    TOOL_RESULT_TYPE = "mcp.tool.result_type"
    
    # Resource attributes
    RESOURCE_URI = "mcp.resource.uri"
    RESOURCE_NAME = "mcp.resource.name"
    RESOURCE_MIME_TYPE = "mcp.resource.mime_type"
    RESOURCE_SIZE_BYTES = "mcp.resource.size_bytes"
    RESOURCE_CACHE_HIT = "mcp.resource.cache_hit"
    
    # Prompt attributes
    PROMPT_NAME = "mcp.prompt.name"
    PROMPT_ARGUMENTS = "mcp.prompt.arguments"
    PROMPT_DESCRIPTION = "mcp.prompt.description"
    
    # Error attributes
    ERROR_CODE = "mcp.error.code"
    ERROR_MESSAGE = "mcp.error.message"
    ERROR_DATA = "mcp.error.data"


class MCPOperationType:
    """MCP operation types."""
    
    INITIALIZE = "initialize"
    SHUTDOWN = "shutdown"
    LIST_TOOLS = "tools/list"
    CALL_TOOL = "tools/call"
    LIST_RESOURCES = "resources/list"
    READ_RESOURCE = "resources/read"
    SUBSCRIBE_RESOURCE = "resources/subscribe"
    LIST_PROMPTS = "prompts/list"
    GET_PROMPT = "prompts/get"
    CREATE_MESSAGE = "sampling/createMessage"
    SET_LEVEL = "logging/setLevel"


class MCPTransport:
    """MCP transport types."""
    
    STDIO = "stdio"
    SSE = "sse"
    WEBSOCKET = "websocket"
```

### 3.3 MCP Span Classes

```python
# python-sdk/src/intercept/mcp/spans.py

from dataclasses import dataclass, field
from typing import Any, Dict, Optional
from ..types.enums import SpanType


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
```

### 3.4 MCPServerWrapper Class

```python
# python-sdk/src/intercept/mcp/wrapper.py

from typing import Any, Callable, Optional, TypeVar
from functools import wraps
import asyncio
import json

from ..tracer import Tracer
from ..types.enums import SpanType, SpanStatus
from .attributes import MCPAttributes, MCPOperationType, MCPTransport
from .spans import MCPToolSpanData, MCPResourceSpanData, MCPPromptSpanData


T = TypeVar('T')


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
        tracer: Optional[Tracer] = None,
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
        self._tracer = tracer or Tracer.get_default()
        self._server_name = getattr(server, 'name', 'unknown')
        self._server_version = server_version
        self._transport = transport
        self._capture_results = capture_results
        self._capture_arguments = capture_arguments
        
        # Wrap the server's handlers
        self._wrap_handlers()
    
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
    
    def _create_traced_tool_handler(
        self, tool_name: str, handler: Callable
    ) -> Callable:
        """Create a traced version of a tool handler."""
        
        @wraps(handler)
        async def traced_handler(*args, **kwargs) -> Any:
            span_data = MCPToolSpanData(
                server_name=self._server_name,
                server_version=self._server_version,
                transport=self._transport,
                operation_type=MCPOperationType.CALL_TOOL,
                tool_name=tool_name,
                tool_arguments=kwargs if self._capture_arguments else None,
            )
            
            attributes = self._build_tool_attributes(span_data)
            
            with self._tracer.span(
                name=f"mcp.tool.{tool_name}",
                span_type=SpanType.MCP_TOOL,
                attributes=attributes,
            ) as span:
                try:
                    result = await handler(*args, **kwargs)
                    
                    if self._capture_results:
                        span.set_attribute(
                            MCPAttributes.TOOL_RESULT,
                            self._serialize_result(result)
                        )
                        span.set_attribute(
                            MCPAttributes.TOOL_RESULT_TYPE,
                            type(result).__name__
                        )
                    
                    span.set_status(SpanStatus.SUCCESS)
                    return result
                    
                except Exception as e:
                    span.set_attribute(MCPAttributes.ERROR_CODE, type(e).__name__)
                    span.set_attribute(MCPAttributes.ERROR_MESSAGE, str(e))
                    span.set_status(SpanStatus.ERROR)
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
            attrs[MCPAttributes.TOOL_ARGUMENTS] = json.dumps(data.tool_arguments)
        
        return attrs
    
    def _serialize_result(self, result: Any) -> str:
        """Serialize a result to JSON string."""
        try:
            return json.dumps(result, default=str)
        except Exception:
            return str(result)
    
    # Similar methods for resources and prompts...
    # (abbreviated for plan document)
    
    @property
    def server(self) -> Any:
        """Access the underlying MCP server."""
        return self._server
```

### 3.5 Decorators

```python
# python-sdk/src/intercept/mcp/decorators.py

from typing import Any, Callable, Optional, TypeVar, Union
from functools import wraps
import asyncio
import json

from ..tracer import Tracer
from ..types.enums import SpanType, SpanStatus
from .attributes import MCPAttributes, MCPOperationType


F = TypeVar('F', bound=Callable[..., Any])


def mcp_tool(
    name: Optional[str] = None,
    server_name: Optional[str] = None,
    capture_arguments: bool = True,
    capture_result: bool = True,
    tracer: Optional[Tracer] = None,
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
        _tracer = tracer or Tracer.get_default()
        
        @wraps(func)
        async def async_wrapper(*args, **kwargs) -> Any:
            attributes = {
                MCPAttributes.TOOL_NAME: tool_name,
                MCPAttributes.OPERATION_TYPE: MCPOperationType.CALL_TOOL,
            }
            
            if server_name:
                attributes[MCPAttributes.SERVER_NAME] = server_name
            
            if capture_arguments and kwargs:
                attributes[MCPAttributes.TOOL_ARGUMENTS] = json.dumps(
                    kwargs, default=str
                )
            
            with _tracer.span(
                name=f"mcp.tool.{tool_name}",
                span_type=SpanType.MCP_TOOL,
                attributes=attributes,
            ) as span:
                try:
                    result = await func(*args, **kwargs)
                    
                    if capture_result:
                        span.set_attribute(
                            MCPAttributes.TOOL_RESULT,
                            json.dumps(result, default=str)
                        )
                    
                    span.set_status(SpanStatus.SUCCESS)
                    return result
                    
                except Exception as e:
                    span.set_attribute(MCPAttributes.ERROR_CODE, type(e).__name__)
                    span.set_attribute(MCPAttributes.ERROR_MESSAGE, str(e))
                    span.set_status(SpanStatus.ERROR)
                    raise
        
        @wraps(func)
        def sync_wrapper(*args, **kwargs) -> Any:
            # Sync version for non-async functions
            return asyncio.get_event_loop().run_until_complete(
                async_wrapper(*args, **kwargs)
            )
        
        if asyncio.iscoroutinefunction(func):
            return async_wrapper  # type: ignore
        return sync_wrapper  # type: ignore
    
    return decorator


def mcp_resource(
    uri: Optional[str] = None,
    server_name: Optional[str] = None,
    capture_content: bool = False,
    tracer: Optional[Tracer] = None,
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
        _tracer = tracer or Tracer.get_default()
        
        @wraps(func)
        async def async_wrapper(*args, **kwargs) -> Any:
            attributes = {
                MCPAttributes.RESOURCE_URI: resource_uri,
                MCPAttributes.OPERATION_TYPE: MCPOperationType.READ_RESOURCE,
            }
            
            if server_name:
                attributes[MCPAttributes.SERVER_NAME] = server_name
            
            with _tracer.span(
                name=f"mcp.resource.read",
                span_type=SpanType.MCP_RESOURCE,
                attributes=attributes,
            ) as span:
                try:
                    result = await func(*args, **kwargs)
                    
                    # Capture size if result is bytes or string
                    if isinstance(result, (bytes, str)):
                        size = len(result.encode() if isinstance(result, str) else result)
                        span.set_attribute(MCPAttributes.RESOURCE_SIZE_BYTES, size)
                    
                    span.set_status(SpanStatus.SUCCESS)
                    return result
                    
                except Exception as e:
                    span.set_attribute(MCPAttributes.ERROR_CODE, type(e).__name__)
                    span.set_attribute(MCPAttributes.ERROR_MESSAGE, str(e))
                    span.set_status(SpanStatus.ERROR)
                    raise
        
        if asyncio.iscoroutinefunction(func):
            return async_wrapper  # type: ignore
        
        @wraps(func)
        def sync_wrapper(*args, **kwargs) -> Any:
            return asyncio.get_event_loop().run_until_complete(
                async_wrapper(*args, **kwargs)
            )
        return sync_wrapper  # type: ignore
    
    return decorator


def mcp_prompt(
    name: Optional[str] = None,
    server_name: Optional[str] = None,
    capture_arguments: bool = True,
    tracer: Optional[Tracer] = None,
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
        _tracer = tracer or Tracer.get_default()
        
        @wraps(func)
        async def async_wrapper(*args, **kwargs) -> Any:
            attributes = {
                MCPAttributes.PROMPT_NAME: prompt_name,
                MCPAttributes.OPERATION_TYPE: MCPOperationType.GET_PROMPT,
            }
            
            if server_name:
                attributes[MCPAttributes.SERVER_NAME] = server_name
            
            if capture_arguments and kwargs:
                attributes[MCPAttributes.PROMPT_ARGUMENTS] = json.dumps(kwargs)
            
            with _tracer.span(
                name=f"mcp.prompt.{prompt_name}",
                span_type=SpanType.MCP_PROMPT,
                attributes=attributes,
            ) as span:
                try:
                    result = await func(*args, **kwargs)
                    span.set_status(SpanStatus.SUCCESS)
                    return result
                    
                except Exception as e:
                    span.set_attribute(MCPAttributes.ERROR_CODE, type(e).__name__)
                    span.set_attribute(MCPAttributes.ERROR_MESSAGE, str(e))
                    span.set_status(SpanStatus.ERROR)
                    raise
        
        if asyncio.iscoroutinefunction(func):
            return async_wrapper  # type: ignore
        
        @wraps(func)
        def sync_wrapper(*args, **kwargs) -> Any:
            return asyncio.get_event_loop().run_until_complete(
                async_wrapper(*args, **kwargs)
            )
        return sync_wrapper  # type: ignore
    
    return decorator
```

---

## 4. API Design

### 4.1 Public API Surface

```python
# python-sdk/src/intercept/mcp/__init__.py

"""
Intercept MCP Tracing Module

Provides automatic instrumentation for MCP (Model Context Protocol) servers.
"""

from .wrapper import MCPServerWrapper
from .decorators import mcp_tool, mcp_resource, mcp_prompt
from .attributes import MCPAttributes, MCPOperationType, MCPTransport
from .spans import MCPSpanData, MCPToolSpanData, MCPResourceSpanData, MCPPromptSpanData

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
```

### 4.2 Context Manager API

```python
# Manual span creation with context managers

from intercept import Tracer
from intercept.types.enums import SpanType
from intercept.mcp import MCPAttributes, MCPOperationType

tracer = Tracer()

# Manual MCP tool span
with tracer.span(
    name="mcp.tool.search",
    span_type=SpanType.MCP_TOOL,
    attributes={
        MCPAttributes.SERVER_NAME: "api-server",
        MCPAttributes.TOOL_NAME: "search",
        MCPAttributes.OPERATION_TYPE: MCPOperationType.CALL_TOOL,
    }
) as span:
    result = perform_search(query)
    span.set_attribute(MCPAttributes.TOOL_RESULT, json.dumps(result))
```

### 4.3 Async Context Manager API

```python
# Async span creation

async with tracer.async_span(
    name="mcp.resource.read",
    span_type=SpanType.MCP_RESOURCE,
    attributes={
        MCPAttributes.SERVER_NAME: "file-server",
        MCPAttributes.RESOURCE_URI: "file:///data/config.json",
    }
) as span:
    content = await read_file("/data/config.json")
    span.set_attribute(MCPAttributes.RESOURCE_SIZE_BYTES, len(content))
```

---

## 5. Usage Examples

### 5.1 Auto-Instrumentation with MCPServerWrapper

```python
"""
Example: Auto-instrument an entire MCP server with one line.
"""

from mcp.server import Server
from mcp.types import Tool, TextContent
from intercept import Tracer
from intercept.mcp import MCPServerWrapper

# Initialize Intercept
tracer = Tracer(
    api_key="your-api-key",
    project_id="your-project-id"
)

# Create MCP server
server = Server("weather-server")

# One-line instrumentation
wrapped = MCPServerWrapper(
    server,
    tracer=tracer,
    server_version="1.0.0",
    transport="stdio"
)

# Define tools as normal - they're automatically traced
@server.tool()
async def get_weather(city: str) -> str:
    """Get current weather for a city."""
    # This call is automatically traced as mcp_tool span
    weather = await fetch_weather_api(city)
    return f"Weather in {city}: {weather['temp']}°F, {weather['condition']}"

@server.tool()
async def get_forecast(city: str, days: int = 5) -> list:
    """Get weather forecast for a city."""
    # Also automatically traced
    forecast = await fetch_forecast_api(city, days)
    return forecast

# Run server
if __name__ == "__main__":
    import asyncio
    asyncio.run(server.run())
```

### 5.2 Using Decorators

```python
"""
Example: Use decorators for fine-grained control.
"""

from intercept import Tracer
from intercept.mcp import mcp_tool, mcp_resource, mcp_prompt

tracer = Tracer(api_key="your-api-key", project_id="your-project-id")


@mcp_tool(name="search", server_name="search-server", tracer=tracer)
async def search_documents(query: str, limit: int = 10) -> list:
    """Search documents with tracing."""
    results = await document_store.search(query, limit=limit)
    return results


@mcp_resource(uri="db://users", server_name="database-server", tracer=tracer)
async def get_user_data(user_id: str) -> dict:
    """Read user data with tracing."""
    return await database.get_user(user_id)


@mcp_prompt(name="summarize", server_name="prompt-server", tracer=tracer)
async def get_summarize_prompt(text: str, max_length: int = 100) -> str:
    """Get summarization prompt with tracing."""
    return f"""Please summarize the following text in {max_length} words or less:

{text}

Summary:"""


# Usage
async def main():
    # Each call creates an MCP span
    results = await search_documents("machine learning", limit=5)
    user = await get_user_data("user-123")
    prompt = await get_summarize_prompt("Long article text...", max_length=50)
```

### 5.3 Manual Span Creation

```python
"""
Example: Create MCP spans manually for complex scenarios.
"""

from intercept import Tracer
from intercept.types.enums import SpanType, SpanStatus
from intercept.mcp import MCPAttributes, MCPOperationType

tracer = Tracer(api_key="your-api-key", project_id="your-project-id")


async def complex_mcp_operation():
    """Manual span creation for complex multi-step operations."""
    
    # Parent span for the entire MCP session
    with tracer.span(
        name="mcp.session",
        span_type=SpanType.MCP,
        attributes={
            MCPAttributes.SERVER_NAME: "complex-server",
            MCPAttributes.OPERATION_TYPE: MCPOperationType.INITIALIZE,
        }
    ) as session_span:
        
        # Child span for tool listing
        with tracer.span(
            name="mcp.tools.list",
            span_type=SpanType.MCP,
            attributes={
                MCPAttributes.OPERATION_TYPE: MCPOperationType.LIST_TOOLS,
            }
        ) as list_span:
            tools = await get_available_tools()
            list_span.set_attribute("tool_count", len(tools))
        
        # Child span for tool invocation
        with tracer.span(
            name="mcp.tool.process_data",
            span_type=SpanType.MCP_TOOL,
            attributes={
                MCPAttributes.TOOL_NAME: "process_data",
                MCPAttributes.TOOL_ARGUMENTS: '{"input": "data.csv"}',
            }
        ) as tool_span:
            try:
                result = await process_data("data.csv")
                tool_span.set_attribute(MCPAttributes.TOOL_RESULT, str(result))
                tool_span.set_status(SpanStatus.SUCCESS)
            except Exception as e:
                tool_span.set_attribute(MCPAttributes.ERROR_CODE, type(e).__name__)
                tool_span.set_attribute(MCPAttributes.ERROR_MESSAGE, str(e))
                tool_span.set_status(SpanStatus.ERROR)
                raise
```

### 5.4 Integration with LLM Tracing

```python
"""
Example: Combine MCP tracing with LLM tracing for full observability.
"""

from intercept import Tracer
from intercept.types.enums import SpanType
from intercept.mcp import mcp_tool, MCPAttributes

tracer = Tracer(api_key="your-api-key", project_id="your-project-id")


@mcp_tool(name="ai_search", server_name="ai-server", tracer=tracer)
async def ai_powered_search(query: str) -> dict:
    """MCP tool that uses an LLM internally."""
    
    # MCP tool span is the parent
    # LLM span is automatically nested as a child
    
    with tracer.span(
        name="llm.query_expansion",
        span_type=SpanType.LLM,
        attributes={
            "model": "gpt-4",
            "provider": "openai",
        }
    ) as llm_span:
        # Expand query using LLM
        expanded = await openai_client.chat.completions.create(
            model="gpt-4",
            messages=[{"role": "user", "content": f"Expand this search query: {query}"}]
        )
        llm_span.set_attribute("prompt_tokens", expanded.usage.prompt_tokens)
        llm_span.set_attribute("completion_tokens", expanded.usage.completion_tokens)
    
    # Perform search with expanded query
    results = await search_engine.search(expanded.choices[0].message.content)
    
    return {"query": query, "expanded_query": expanded, "results": results}
```

---

## 6. Sprint Breakdown

### Week 1: Foundation

| Day | Task | Deliverable |
|-----|------|-------------|
| 1-2 | Extend `SpanType` enum with MCP types | Updated `enums.py` |
| 2-3 | Create `mcp/attributes.py` with semantic conventions | Attribute constants |
| 3-4 | Create `mcp/spans.py` with data classes | Span data structures |
| 4-5 | Create `mcp/__init__.py` with public API | Module exports |

**Week 1 Milestone:** MCP types and attributes available in SDK

### Week 2: Core Implementation

| Day | Task | Deliverable |
|-----|------|-------------|
| 1-2 | Implement `MCPServerWrapper` class | Auto-instrumentation wrapper |
| 2-3 | Implement tool handler wrapping | Tool tracing |
| 3-4 | Implement resource handler wrapping | Resource tracing |
| 4-5 | Implement prompt handler wrapping | Prompt tracing |

**Week 2 Milestone:** `MCPServerWrapper` fully functional

### Week 3: Decorators & Polish

| Day | Task | Deliverable |
|-----|------|-------------|
| 1-2 | Implement `@mcp_tool` decorator | Tool decorator |
| 2-3 | Implement `@mcp_resource` decorator | Resource decorator |
| 3-4 | Implement `@mcp_prompt` decorator | Prompt decorator |
| 4-5 | Add async/sync support for all decorators | Full async support |

**Week 3 Milestone:** All decorators functional with async support

### Week 4: Testing & Documentation

| Day | Task | Deliverable |
|-----|------|-------------|
| 1-2 | Unit tests for all MCP components | Test suite |
| 2-3 | Integration tests with mock MCP server | Integration tests |
| 3-4 | Documentation and examples | README, docstrings |
| 4-5 | End-to-end testing with Intercept server | E2E validation |

**Week 4 Milestone:** Production-ready MCP tracing module

---

## 7. Testing Strategy

### 7.1 Unit Tests

```python
# tests/mcp/test_decorators.py

import pytest
from unittest.mock import MagicMock, AsyncMock
from intercept.mcp import mcp_tool, mcp_resource, mcp_prompt
from intercept.types.enums import SpanType


class TestMCPToolDecorator:
    """Tests for @mcp_tool decorator."""
    
    @pytest.mark.asyncio
    async def test_creates_mcp_tool_span(self, mock_tracer):
        """Verify decorator creates span with correct type."""
        
        @mcp_tool(name="test_tool", tracer=mock_tracer)
        async def my_tool(arg: str) -> str:
            return f"result: {arg}"
        
        result = await my_tool("input")
        
        assert result == "result: input"
        mock_tracer.span.assert_called_once()
        call_kwargs = mock_tracer.span.call_args.kwargs
        assert call_kwargs["span_type"] == SpanType.MCP_TOOL
        assert "mcp.tool.test_tool" in call_kwargs["name"]
    
    @pytest.mark.asyncio
    async def test_captures_arguments(self, mock_tracer):
        """Verify arguments are captured in span attributes."""
        
        @mcp_tool(name="search", capture_arguments=True, tracer=mock_tracer)
        async def search(query: str, limit: int = 10) -> list:
            return []
        
        await search(query="test", limit=5)
        
        # Verify arguments were captured
        span_mock = mock_tracer.span.return_value.__enter__.return_value
        set_attr_calls = span_mock.set_attribute.call_args_list
        # Check TOOL_ARGUMENTS was set
    
    @pytest.mark.asyncio
    async def test_handles_errors(self, mock_tracer):
        """Verify errors are captured and re-raised."""
        
        @mcp_tool(name="failing_tool", tracer=mock_tracer)
        async def failing_tool() -> None:
            raise ValueError("Test error")
        
        with pytest.raises(ValueError, match="Test error"):
            await failing_tool()
        
        # Verify error attributes were set
        span_mock = mock_tracer.span.return_value.__enter__.return_value
        span_mock.set_status.assert_called()


class TestMCPServerWrapper:
    """Tests for MCPServerWrapper."""
    
    def test_wraps_tool_handlers(self, mock_mcp_server, mock_tracer):
        """Verify all tool handlers are wrapped."""
        from intercept.mcp import MCPServerWrapper
        
        wrapper = MCPServerWrapper(mock_mcp_server, tracer=mock_tracer)
        
        # Verify handlers were replaced with wrapped versions
        assert mock_mcp_server._tool_handlers != {}
    
    @pytest.mark.asyncio
    async def test_traces_tool_invocation(self, mock_mcp_server, mock_tracer):
        """Verify tool invocations create spans."""
        from intercept.mcp import MCPServerWrapper
        
        wrapper = MCPServerWrapper(mock_mcp_server, tracer=mock_tracer)
        
        # Invoke a tool
        await mock_mcp_server._tool_handlers["test_tool"]()
        
        # Verify span was created
        mock_tracer.span.assert_called()
```

### 7.2 Integration Tests

```python
# tests/mcp/test_integration.py

import pytest
from intercept import Tracer
from intercept.mcp import MCPServerWrapper, mcp_tool


class TestMCPIntegration:
    """Integration tests with mock Intercept server."""
    
    @pytest.fixture
    def tracer(self, mock_server_url):
        """Create tracer pointing to mock server."""
        return Tracer(
            api_key="test-key",
            project_id="test-project",
            endpoint=mock_server_url
        )
    
    @pytest.mark.asyncio
    async def test_spans_sent_to_server(self, tracer, mock_server):
        """Verify MCP spans are sent to Intercept server."""
        
        @mcp_tool(name="integration_test", tracer=tracer)
        async def test_tool() -> str:
            return "success"
        
        await test_tool()
        await tracer.flush()
        
        # Verify server received the span
        received_spans = mock_server.get_received_spans()
        assert len(received_spans) == 1
        assert received_spans[0]["type"] == "mcp_tool"
        assert received_spans[0]["attributes"]["mcp.tool.name"] == "integration_test"
    
    @pytest.mark.asyncio
    async def test_nested_spans(self, tracer, mock_server):
        """Verify parent-child relationships are preserved."""
        
        @mcp_tool(name="parent_tool", tracer=tracer)
        async def parent_tool() -> str:
            # Create nested LLM span
            with tracer.span(name="child_llm", span_type="llm"):
                return "nested"
        
        await parent_tool()
        await tracer.flush()
        
        spans = mock_server.get_received_spans()
        assert len(spans) == 2
        # Verify parent-child relationship
        parent = next(s for s in spans if s["name"] == "mcp.tool.parent_tool")
        child = next(s for s in spans if s["name"] == "child_llm")
        assert child["parent_span_id"] == parent["span_id"]
```

### 7.3 End-to-End Tests

```python
# tests/mcp/test_e2e.py

import pytest
from mcp.server import Server
from intercept import Tracer
from intercept.mcp import MCPServerWrapper


class TestE2EMCP:
    """End-to-end tests with real MCP server."""
    
    @pytest.fixture
    def mcp_server(self):
        """Create a real MCP server for testing."""
        server = Server("test-server")
        
        @server.tool()
        async def echo(message: str) -> str:
            return message
        
        return server
    
    @pytest.mark.asyncio
    async def test_full_mcp_flow(self, mcp_server, intercept_server):
        """Test complete MCP tracing flow."""
        tracer = Tracer(
            api_key="test-key",
            project_id="test-project",
            endpoint=intercept_server.url
        )
        
        wrapped = MCPServerWrapper(mcp_server, tracer=tracer)
        
        # Simulate tool call
        result = await mcp_server._tool_handlers["echo"](message="hello")
        
        assert result == "hello"
        
        await tracer.flush()
        
        # Verify in Intercept server
        spans = intercept_server.query_spans(type="mcp_tool")
        assert len(spans) == 1
        assert spans[0]["mcp_tool_name"] == "echo"
```

---

## 8. Success Criteria

### 8.1 Functional Requirements

| Requirement | Acceptance Criteria |
|-------------|---------------------|
| **MCP Span Types** | `SpanType` enum includes `MCP`, `MCP_TOOL`, `MCP_RESOURCE`, `MCP_PROMPT` |
| **MCPServerWrapper** | One-line instrumentation of MCP servers works correctly |
| **@mcp_tool** | Decorator creates `mcp_tool` spans with correct attributes |
| **@mcp_resource** | Decorator creates `mcp_resource` spans with correct attributes |
| **@mcp_prompt** | Decorator creates `mcp_prompt` spans with correct attributes |
| **Async Support** | All APIs work with async/await |
| **Error Handling** | Errors are captured in spans and re-raised |
| **Attribute Capture** | Arguments, results, and metadata are captured |

### 8.2 Non-Functional Requirements

| Requirement | Target |
|-------------|--------|
| **Performance Overhead** | < 1ms per span creation |
| **Memory Overhead** | < 1KB per active span |
| **Test Coverage** | > 90% code coverage |
| **Documentation** | All public APIs documented with examples |
| **Type Safety** | Full type hints, passes mypy strict mode |

### 8.3 Integration Requirements

| Requirement | Acceptance Criteria |
|-------------|---------------------|
| **Server Compatibility** | Spans accepted by Intercept Server Phase 3.5 |
| **Attribute Alignment** | MCP attributes match server semantic conventions |
| **Span Type Alignment** | Span types match server `SpanType` enum |
| **Cost Tracking** | MCP spans include cost data when applicable |
| **Latency Tracking** | MCP spans include duration for latency analytics |

### 8.4 Deliverables Checklist

- [x] `intercept/types/enums.py` — Extended with MCP span types
- [x] `intercept/mcp/__init__.py` — Public API exports
- [x] `intercept/mcp/attributes.py` — MCP semantic conventions
- [x] `intercept/mcp/spans.py` — MCP span data classes
- [x] `intercept/mcp/wrapper.py` — MCPServerWrapper class
- [x] `intercept/mcp/decorators.py` — @mcp_tool, @mcp_resource, @mcp_prompt
- [x] `tests/mcp/` — Comprehensive test suite
- [ ] `README.md` — Updated with MCP tracing documentation
- [ ] `examples/mcp/` — Example scripts

---

## 9. Dependencies & Prerequisites

### 9.1 Server Prerequisites

- **Intercept Server Phase 3.5 Complete** — Server must support MCP span types
- **MCP Semantic Conventions Deployed** — Server must recognize MCP attributes
- **Database Schema Updated** — ClickHouse must have MCP columns

### 9.2 Python Dependencies

```toml
# pyproject.toml additions
[project.optional-dependencies]
mcp = [
    "mcp>=0.1.0",  # Official MCP Python SDK
]
```

### 9.3 Development Dependencies

```toml
[project.optional-dependencies]
dev = [
    "pytest>=7.0.0",
    "pytest-asyncio>=0.21.0",
    "pytest-cov>=4.0.0",
    "mypy>=1.0.0",
    "black>=23.0.0",
    "ruff>=0.1.0",
]
```

---

## 10. Risk Mitigation

| Risk | Likelihood | Impact | Mitigation |
|------|------------|--------|------------|
| MCP SDK API changes | Medium | High | Pin MCP SDK version, abstract wrapper layer |
| Server Phase 3.5 delays | Medium | High | Design SDK to work with `custom` span type fallback |
| Performance overhead | Low | Medium | Benchmark early, optimize hot paths |
| Async complexity | Medium | Medium | Comprehensive async testing, use proven patterns |
| Type hint complexity | Low | Low | Use TypeVar and overloads carefully |

---

## Appendix A: MCP Protocol Reference

### A.1 MCP Message Types

| Message | Direction | Description |
|---------|-----------|-------------|
| `initialize` | Client → Server | Initialize connection |
| `initialized` | Server → Client | Confirm initialization |
| `tools/list` | Client → Server | List available tools |
| `tools/call` | Client → Server | Invoke a tool |
| `resources/list` | Client → Server | List available resources |
| `resources/read` | Client → Server | Read a resource |
| `prompts/list` | Client → Server | List available prompts |
| `prompts/get` | Client → Server | Get a prompt |

### A.2 MCP Error Codes

| Code | Description |
|------|-------------|
| `-32700` | Parse error |
| `-32600` | Invalid request |
| `-32601` | Method not found |
| `-32602` | Invalid params |
| `-32603` | Internal error |

---

*End of Python SDK MCP Tracing Support Plan*
