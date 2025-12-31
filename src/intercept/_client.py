"""Main Intercept client implementation."""

from __future__ import annotations

import atexit
import logging
from contextlib import contextmanager
from typing import Any, Generator

from ._config import InterceptConfig, create_config
from ._context import (
    ContextScope,
    get_current_session_id,
    get_current_span,
    get_current_trace,
    set_current_session_id,
)
from ._sampler import Sampler
from ._tracer import Tracer
from ._transport import Transport
from ._utils import generate_session_id
from .types import Event, EventLevel, EventType, Span, SpanStatus, SpanType, Trace

logger = logging.getLogger("intercept")


class InterceptClient:
    """Main client for the Intercept SDK."""

    _instance: "InterceptClient | None" = None

    def __init__(self, config: InterceptConfig) -> None:
        """Initialize the Intercept client.
        
        Args:
            config: SDK configuration
        """
        self._config = config
        self._transport = Transport(config)
        self._sampler = Sampler(config)
        self._tracer = Tracer(config, self._sampler, self._transport)
        self._initialized = False

        # Set up logging
        if config.debug:
            logging.basicConfig(level=logging.DEBUG)
            logger.setLevel(logging.DEBUG)

    def _ensure_initialized(self) -> None:
        """Ensure the client is initialized."""
        if not self._initialized and not self._config.disabled:
            self._transport.start()
            self._initialized = True
            atexit.register(self.shutdown)

    @classmethod
    def get_instance(cls) -> "InterceptClient | None":
        """Get the singleton client instance."""
        return cls._instance

    @classmethod
    def initialize(cls, **kwargs: Any) -> "InterceptClient":
        """Initialize the singleton client.
        
        Args:
            **kwargs: Configuration options
        
        Returns:
            The initialized client
        """
        if cls._instance is not None:
            logger.warning("Intercept client already initialized, reinitializing...")
            cls._instance.shutdown()
        
        config = create_config(**kwargs)
        cls._instance = cls(config)
        
        if not config.disabled:
            cls._instance._ensure_initialized()
            logger.info("Intercept client initialized")
        else:
            logger.info("Intercept client disabled")
        
        return cls._instance

    def shutdown(self) -> None:
        """Shutdown the client gracefully."""
        if self._initialized:
            self._transport.stop()
            self._initialized = False
            logger.info("Intercept client shutdown")

    def flush(self) -> None:
        """Force flush all pending data."""
        if self._initialized:
            self._transport.flush()

    def is_enabled(self) -> bool:
        """Check if the SDK is enabled."""
        return not self._config.disabled and self._initialized

    def set_sample_rate(self, rate: float) -> None:
        """Update the sampling rate at runtime.
        
        Args:
            rate: New sampling rate (0.0 to 1.0)
        """
        self._sampler.update_rate(rate)

    # Trace API
    def trace(
        self,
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
        """
        self._ensure_initialized()
        return self._tracer.trace_context(
            name=name,
            user_id=user_id,
            session_id=session_id,
            metadata=metadata,
            tags=tags,
        )

    # Span API
    def span(
        self,
        name: str,
        type: SpanType | str = SpanType.CUSTOM,
        metadata: dict[str, Any] | None = None,
        tags: list[str] | None = None,
        sample_rate: float | None = None,
    ) -> Generator[Span, None, None]:
        """Create a span context manager.
        
        Args:
            name: Span name
            type: Span type
            metadata: Span metadata
            tags: Span tags
            sample_rate: Override sample rate
        
        Yields:
            The created Span object
        """
        self._ensure_initialized()
        return self._tracer.span_context(
            name=name,
            span_type=type,
            metadata=metadata,
            tags=tags,
            sample_rate=sample_rate,
        )

    def start_span(
        self,
        name: str,
        type: SpanType | str = SpanType.CUSTOM,
        metadata: dict[str, Any] | None = None,
        tags: list[str] | None = None,
    ) -> Span:
        """Start a span manually (remember to call end()).
        
        Args:
            name: Span name
            type: Span type
            metadata: Span metadata
            tags: Span tags
        
        Returns:
            The created Span object
        """
        self._ensure_initialized()
        return self._tracer.create_span(
            name=name,
            span_type=type,
            metadata=metadata,
            tags=tags,
        )

    def end_span(self, span: Span, status: SpanStatus = SpanStatus.SUCCESS) -> None:
        """End a manually started span.
        
        Args:
            span: Span to end
            status: Final status
        """
        self._tracer.end_span(span, status)

    # Event API
    def event(
        self,
        name: str,
        type: EventType | str = EventType.LOG,
        level: EventLevel | str = EventLevel.INFO,
        message: str | None = None,
        attributes: dict[str, Any] | None = None,
    ) -> Event:
        """Log an event to the current span.
        
        Args:
            name: Event name
            type: Event type
            level: Event level
            message: Event message
            attributes: Event attributes
        
        Returns:
            The created Event object
        """
        self._ensure_initialized()
        return self._tracer.create_event(
            name=name,
            event_type=type,
            level=level,
            message=message,
            attributes=attributes,
        )

    # Session API
    @contextmanager
    def session(
        self,
        session_id: str | None = None,
        user_id: str | None = None,
    ) -> Generator[str, None, None]:
        """Create a session context.
        
        Args:
            session_id: Session ID (generated if not provided)
            user_id: User identifier
        
        Yields:
            The session ID
        """
        self._ensure_initialized()
        
        sid = session_id or generate_session_id()
        previous_session = get_current_session_id()
        set_current_session_id(sid)
        
        try:
            with ContextScope(session_id=sid, user_id=user_id):
                yield sid
        finally:
            set_current_session_id(previous_session)

    # Context accessors
    def get_current_trace(self) -> Trace | None:
        """Get the current active trace."""
        return get_current_trace()

    def get_current_span(self) -> Span | None:
        """Get the current active span."""
        return get_current_span()

    def current_span(self) -> Span | None:
        """Alias for get_current_span."""
        return get_current_span()

    def get_current_session_id(self) -> str | None:
        """Get the current session ID."""
        return get_current_session_id()

    # Properties
    @property
    def config(self) -> InterceptConfig:
        """Get the current configuration."""
        return self._config

    @property
    def sampler(self) -> Sampler:
        """Get the sampler instance."""
        return self._sampler

    @property
    def tracer(self) -> Tracer:
        """Get the tracer instance."""
        return self._tracer

