"""Tracer implementation for the Intercept SDK."""

from __future__ import annotations

import logging
import traceback
from contextlib import contextmanager
from datetime import datetime
from typing import TYPE_CHECKING, Any, Generator

from ._context import (
    ContextScope,
    get_current_session_id,
    get_current_span,
    get_current_trace,
    set_current_span,
    set_current_trace,
)
from ._utils import generate_event_id, generate_span_id, generate_trace_id
from .types import Event, EventLevel, EventType, Span, SpanStatus, SpanType, Trace

if TYPE_CHECKING:
    from ._config import InterceptConfig
    from ._sampler import Sampler
    from ._transport import Transport

logger = logging.getLogger("intercept")


class Tracer:
    """Creates and manages traces and spans."""

    def __init__(
        self,
        config: "InterceptConfig",
        sampler: "Sampler",
        transport: "Transport",
    ) -> None:
        """Initialize the tracer.
        
        Args:
            config: SDK configuration
            sampler: Sampler for sampling decisions
            transport: Transport for sending data
        """
        self._config = config
        self._sampler = sampler
        self._transport = transport

    def create_trace(
        self,
        name: str,
        user_id: str | None = None,
        session_id: str | None = None,
        metadata: dict[str, Any] | None = None,
        tags: list[str] | None = None,
    ) -> Trace:
        """Create a new trace.
        
        Args:
            name: Trace name
            user_id: User identifier
            session_id: Session identifier
            metadata: Trace metadata
            tags: Trace tags
        
        Returns:
            New Trace object
        """
        trace = Trace(
            trace_id=generate_trace_id(),
            name=name,
            user_id=user_id,
            session_id=session_id,
            project_id=self._config.project_id,
            environment=self._config.environment,
            release=self._config.release,
            metadata=metadata or {},
            tags=tags or [],
        )
        
        logger.debug(f"Created trace: {trace.trace_id} ({name})")
        return trace

    def create_span(
        self,
        name: str,
        trace_id: str | None = None,
        parent_span_id: str | None = None,
        span_type: SpanType | str = SpanType.CUSTOM,
        metadata: dict[str, Any] | None = None,
        tags: list[str] | None = None,
    ) -> Span:
        """Create a new span.
        
        Args:
            name: Span name
            trace_id: Parent trace ID (uses current trace if not provided)
            parent_span_id: Parent span ID (uses current span if not provided)
            span_type: Span type
            metadata: Span metadata
            tags: Span tags
        
        Returns:
            New Span object
        """
        # Get trace ID from context if not provided
        if trace_id is None:
            current_trace = get_current_trace()
            if current_trace:
                trace_id = current_trace.trace_id
            else:
                # Check if there's a current span - use its trace_id for consistency
                # This ensures nested @intercept calls share the same trace
                current_span = get_current_span()
                if current_span and current_span.trace_id:
                    trace_id = current_span.trace_id
                else:
                    # No trace context exists, generate new trace_id
                    trace_id = generate_trace_id()
        
        # Get parent span ID and depth from context if not provided
        depth = 0
        if parent_span_id is None:
            current_span = get_current_span()
            if current_span:
                parent_span_id = current_span.span_id
                # Inherit depth from parent span + 1
                depth = current_span.depth + 1
        
        # Convert string type to enum
        if isinstance(span_type, str):
            try:
                span_type = SpanType(span_type)
            except ValueError:
                span_type = SpanType.CUSTOM
        
        # Get session_id from context for grouping traces
        session_id = get_current_session_id()
        
        span = Span(
            span_id=generate_span_id(),
            trace_id=trace_id,
            session_id=session_id,
            parent_span_id=parent_span_id,
            depth=depth,
            name=name,
            type=span_type,
            status=SpanStatus.RUNNING,
            metadata=metadata or {},
            tags=tags or [],
        )
        
        logger.debug(f"Created span: {span.span_id} ({name})")
        return span

    def end_span(self, span: Span, status: SpanStatus = SpanStatus.SUCCESS) -> None:
        """End a span and queue it for sending.
        
        Args:
            span: Span to end
            status: Final status
        """
        span.end(status)
        self._transport.send(span.to_dict())
        logger.debug(f"Ended span: {span.span_id} ({span.name}) - {status.value}")

    def end_trace(self, trace: Trace) -> None:
        """End a trace.
        
        Args:
            trace: Trace to end
        """
        trace.end()
        logger.debug(f"Ended trace: {trace.trace_id} ({trace.name})")

    def create_event(
        self,
        name: str,
        span_id: str | None = None,
        trace_id: str | None = None,
        event_type: EventType | str = EventType.LOG,
        level: EventLevel | str = EventLevel.INFO,
        message: str | None = None,
        attributes: dict[str, Any] | None = None,
    ) -> Event:
        """Create a new event.
        
        Args:
            name: Event name
            span_id: Parent span ID
            trace_id: Parent trace ID
            event_type: Event type
            level: Event level
            message: Event message
            attributes: Event attributes
        
        Returns:
            New Event object
        """
        # Get IDs from context if not provided
        if span_id is None:
            current_span = get_current_span()
            if current_span:
                span_id = current_span.span_id
        
        if trace_id is None:
            current_trace = get_current_trace()
            if current_trace:
                trace_id = current_trace.trace_id
        
        # Convert string types to enums
        if isinstance(event_type, str):
            try:
                event_type = EventType(event_type)
            except ValueError:
                event_type = EventType.LOG
        
        if isinstance(level, str):
            try:
                level = EventLevel(level)
            except ValueError:
                level = EventLevel.INFO
        
        event = Event(
            event_id=generate_event_id(),
            span_id=span_id or "",
            trace_id=trace_id or "",
            name=name,
            type=event_type,
            level=level,
            message=message,
            attributes=attributes or {},
        )
        
        # Add to current span if available
        current_span = get_current_span()
        if current_span:
            current_span.add_event(event)
        
        logger.debug(f"Created event: {event.event_id} ({name})")
        return event

    @contextmanager
    def trace_context(
        self,
        name: str,
        user_id: str | None = None,
        session_id: str | None = None,
        metadata: dict[str, Any] | None = None,
        tags: list[str] | None = None,
    ) -> Generator[Trace, None, None]:
        """Context manager for creating a trace.
        
        Args:
            name: Trace name
            user_id: User identifier
            session_id: Session identifier
            metadata: Trace metadata
            tags: Trace tags
        
        Yields:
            The created Trace object
        """
        trace = self.create_trace(
            name=name,
            user_id=user_id,
            session_id=session_id,
            metadata=metadata,
            tags=tags,
        )
        
        with ContextScope(trace=trace):
            set_current_trace(trace)
            try:
                yield trace
            finally:
                self.end_trace(trace)

    @contextmanager
    def span_context(
        self,
        name: str,
        span_type: SpanType | str = SpanType.CUSTOM,
        metadata: dict[str, Any] | None = None,
        tags: list[str] | None = None,
        sample_rate: float | None = None,
    ) -> Generator[Span, None, None]:
        """Context manager for creating a span.
        
        Args:
            name: Span name
            span_type: Span type
            metadata: Span metadata
            tags: Span tags
            sample_rate: Override sample rate
        
        Yields:
            The created Span object
        """
        # Check if we should sample
        if not self._sampler.should_sample(
            name=name,
            span_type=span_type if isinstance(span_type, str) else span_type.value,
            metadata=metadata,
            override_rate=sample_rate,
        ):
            # Return a dummy span that won't be recorded
            dummy = Span(
                span_id="",
                trace_id="",
                name=name,
            )
            yield dummy
            return
        
        span = self.create_span(
            name=name,
            span_type=span_type,
            metadata=metadata,
            tags=tags,
        )
        
        previous_span = get_current_span()
        set_current_span(span)
        
        try:
            yield span
            self.end_span(span, SpanStatus.SUCCESS)
        except Exception as e:
            # Capture error
            span.set_error(
                error_type=type(e).__name__,
                error_message=str(e),
                stacktrace=traceback.format_exc(),
            )
            self.end_span(span, SpanStatus.ERROR)
            raise
        finally:
            set_current_span(previous_span)

    def record_exception(self, exception: Exception, span: Span | None = None) -> None:
        """Record an exception on a span.
        
        Args:
            exception: Exception to record
            span: Span to record on (uses current span if not provided)
        """
        target_span = span or get_current_span()
        if target_span:
            target_span.set_error(
                error_type=type(exception).__name__,
                error_message=str(exception),
                stacktrace=traceback.format_exc(),
            )

