"""Intercept Python SDK - Zero-friction instrumentation for AI/ML applications.

Usage:
    from intercept import init, intercept
    
    # Initialize
    init(api_key="int_...")
    
    # Use the @intercept decorator
    @intercept
    def my_function():
        return "Hello, World!"
    
    # With options
    @intercept(name="custom-name", type="llm")
    def llm_call():
        return call_openai()
    
    # Or use context managers
    from intercept import trace, span
    
    with trace("my-trace"):
        with span("my-span") as s:
            s.set_input({"query": "..."})
            result = process()
            s.set_output(result)
"""

from __future__ import annotations

from typing import Any, Generator

# Import types
from .types import (
    Event,
    EventLevel,
    EventType,
    Span,
    SpanStatus,
    SpanType,
    Trace,
)

# Import decorator
from .decorators import intercept

# Import integrations
from .integrations import patch_openai, patch_anthropic

# Import MCP module
from . import mcp

# Import client (for internal use)
from ._client import InterceptClient

__version__ = "1.0.0"

__all__ = [
    # Initialization
    "init",
    "shutdown",
    "flush",
    "is_enabled",
    "set_sample_rate",
    # Tracing
    "trace",
    "span",
    "event",
    "session",
    # Context
    "get_current_trace",
    "get_current_span",
    "current_span",
    "get_current_session_id",
    # Decorator
    "intercept",
    # Types
    "Trace",
    "Span",
    "Event",
    "SpanType",
    "SpanStatus",
    "EventType",
    "EventLevel",
    # Integrations
    "patch_openai",
    "patch_anthropic",
    # MCP Module
    "mcp",
    # Version
    "__version__",
]


def init(
    api_key: str | None = None,
    project_id: str | None = None,
    environment: str | None = None,
    release: str | None = None,
    base_url: str = "https://api.intercept.dev",
    sample_rate: float = 1.0,
    batch_size: int = 100,
    flush_interval: float = 5.0,
    max_queue_size: int = 10000,
    debug: bool = False,
    disabled: bool = False,
    **kwargs: Any,
) -> InterceptClient:
    """Initialize the Intercept SDK.
    
    Args:
        api_key: API key for authentication (or set INTERCEPT_API_KEY env var)
        project_id: Project identifier
        environment: Environment name (e.g., "production", "staging")
        release: Release version
        base_url: Intercept server URL
        sample_rate: Sampling rate (0.0 to 1.0)
        batch_size: Number of spans to batch before sending
        flush_interval: Seconds between automatic flushes
        max_queue_size: Maximum queue size before dropping spans
        debug: Enable debug logging
        disabled: Disable all tracing
        **kwargs: Additional configuration options
    
    Returns:
        The initialized InterceptClient instance
    
    Example:
        import intercept
        
        intercept.init(api_key="int_...")
    """
    return InterceptClient.initialize(
        api_key=api_key,
        project_id=project_id,
        environment=environment,
        release=release,
        base_url=base_url,
        sample_rate=sample_rate,
        batch_size=batch_size,
        flush_interval=flush_interval,
        max_queue_size=max_queue_size,
        debug=debug,
        disabled=disabled,
        **kwargs,
    )


def shutdown() -> None:
    """Shutdown the Intercept SDK gracefully.
    
    Flushes any pending data and stops background workers.
    
    Example:
        intercept.shutdown()
    """
    client = InterceptClient.get_instance()
    if client:
        client.shutdown()


def flush() -> None:
    """Force flush all pending data to the server.
    
    Example:
        intercept.flush()
    """
    client = InterceptClient.get_instance()
    if client:
        client.flush()


def is_enabled() -> bool:
    """Check if the SDK is enabled.
    
    Returns:
        True if the SDK is initialized and not disabled
    
    Example:
        if intercept.is_enabled():
            print("Tracing is active")
    """
    client = InterceptClient.get_instance()
    return client.is_enabled() if client else False


def set_sample_rate(rate: float) -> None:
    """Update the sampling rate at runtime.
    
    Args:
        rate: New sampling rate (0.0 to 1.0)
    
    Example:
        intercept.set_sample_rate(0.5)  # Sample 50% of traces
    """
    client = InterceptClient.get_instance()
    if client:
        client.set_sample_rate(rate)


def trace(
    name: str,
    user_id: str | None = None,
    session_id: str | None = None,
    metadata: dict[str, Any] | None = None,
    tags: list[str] | None = None,
) -> Generator[Trace, None, None]:
    """Create a trace context manager.
    
    Args:
        name: Trace name
        user_id: User identifier
        session_id: Session identifier
        metadata: Trace metadata
        tags: Trace tags
    
    Yields:
        The created Trace object
    
    Example:
        with intercept.trace("my-workflow", user_id="user-123") as trace:
            # All spans created here belong to this trace
            process_request()
    """
    client = InterceptClient.get_instance()
    if client:
        return client.trace(
            name=name,
            user_id=user_id,
            session_id=session_id,
            metadata=metadata,
            tags=tags,
        )
    # Return a no-op context manager if not initialized
    from contextlib import nullcontext
    return nullcontext(Trace(trace_id="", name=name))


def span(
    name: str,
    type: SpanType | str = SpanType.CUSTOM,
    metadata: dict[str, Any] | None = None,
    tags: list[str] | None = None,
    sample_rate: float | None = None,
) -> Generator[Span, None, None]:
    """Create a span context manager.
    
    Args:
        name: Span name
        type: Span type (llm, tool, retrieval, embedding, agent, chain, custom)
        metadata: Span metadata
        tags: Span tags
        sample_rate: Override the default sample rate
    
    Yields:
        The created Span object
    
    Example:
        with intercept.span("process-data", type="tool") as span:
            span.set_input({"data": input_data})
            result = process(input_data)
            span.set_output(result)
    """
    client = InterceptClient.get_instance()
    if client:
        return client.span(
            name=name,
            type=type,
            metadata=metadata,
            tags=tags,
            sample_rate=sample_rate,
        )
    # Return a no-op context manager if not initialized
    from contextlib import nullcontext
    return nullcontext(Span(span_id="", trace_id="", name=name))


def event(
    name: str,
    type: EventType | str = EventType.LOG,
    level: EventLevel | str = EventLevel.INFO,
    message: str | None = None,
    attributes: dict[str, Any] | None = None,
) -> Event | None:
    """Log an event to the current span.
    
    Args:
        name: Event name
        type: Event type (log, metric, error, custom)
        level: Event level (debug, info, warning, error, critical)
        message: Event message
        attributes: Event attributes
    
    Returns:
        The created Event object, or None if not initialized
    
    Example:
        intercept.event(
            name="cache-miss",
            type="metric",
            message="Cache miss for key",
            attributes={"key": "user_123"}
        )
    """
    client = InterceptClient.get_instance()
    if client:
        return client.event(
            name=name,
            type=type,
            level=level,
            message=message,
            attributes=attributes,
        )
    return None


def session(
    session_id: str | None = None,
    user_id: str | None = None,
) -> Generator[str, None, None]:
    """Create a session context.
    
    All traces created within this context belong to the same session.
    
    Args:
        session_id: Session ID (generated if not provided)
        user_id: User identifier
    
    Yields:
        The session ID
    
    Example:
        with intercept.session(user_id="user-123") as session_id:
            with intercept.trace("turn-1"):
                handle_message(msg1)
            with intercept.trace("turn-2"):
                handle_message(msg2)
    """
    client = InterceptClient.get_instance()
    if client:
        return client.session(session_id=session_id, user_id=user_id)
    # Return a no-op context manager if not initialized
    from contextlib import nullcontext
    return nullcontext(session_id or "")


def get_current_trace() -> Trace | None:
    """Get the current active trace.
    
    Returns:
        The current Trace, or None if no trace is active
    
    Example:
        trace = intercept.get_current_trace()
        if trace:
            print(f"Current trace: {trace.trace_id}")
    """
    client = InterceptClient.get_instance()
    if client:
        return client.get_current_trace()
    return None


def get_current_span() -> Span | None:
    """Get the current active span.
    
    Returns:
        The current Span, or None if no span is active
    
    Example:
        span = intercept.get_current_span()
        if span:
            span.set_metadata({"key": "value"})
    """
    client = InterceptClient.get_instance()
    if client:
        return client.get_current_span()
    return None


def current_span() -> Span | None:
    """Alias for get_current_span().
    
    Returns:
        The current Span, or None if no span is active
    """
    return get_current_span()


def get_current_session_id() -> str | None:
    """Get the current session ID.
    
    Returns:
        The current session ID, or None if no session is active
    
    Example:
        session_id = intercept.get_current_session_id()
    """
    client = InterceptClient.get_instance()
    if client:
        return client.get_current_session_id()
    return None

