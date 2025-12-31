"""Tests for type definitions."""

import pytest
from datetime import datetime
from intercept.types import (
    Trace,
    Span,
    Event,
    SpanType,
    SpanStatus,
    EventType,
    EventLevel,
)


class TestSpan:
    """Tests for Span type."""

    def test_span_creation(self):
        """Test basic span creation."""
        span = Span(
            span_id="span_123",
            trace_id="trace_456",
            name="test-span",
        )
        
        assert span.span_id == "span_123"
        assert span.trace_id == "trace_456"
        assert span.name == "test-span"
        assert span.type == SpanType.CUSTOM
        assert span.status == SpanStatus.PENDING

    def test_span_set_input_output(self):
        """Test setting input and output."""
        span = Span(span_id="s1", trace_id="t1", name="test")
        
        span.set_input({"query": "hello"})
        span.set_output({"response": "world"})
        
        assert span.input == {"query": "hello"}
        assert span.output == {"response": "world"}

    def test_span_set_tokens(self):
        """Test setting token counts."""
        span = Span(span_id="s1", trace_id="t1", name="test")
        
        span.set_tokens(prompt=100, completion=50)
        
        assert span.prompt_tokens == 100
        assert span.completion_tokens == 50
        assert span.total_tokens == 150

    def test_span_set_error(self):
        """Test setting error information."""
        span = Span(span_id="s1", trace_id="t1", name="test")
        
        span.set_error("ValueError", "test error", "traceback...")
        
        assert span.status == SpanStatus.ERROR
        assert span.error_type == "ValueError"
        assert span.error_message == "test error"
        assert span.error_stacktrace == "traceback..."

    def test_span_end(self):
        """Test ending a span."""
        span = Span(span_id="s1", trace_id="t1", name="test")
        
        span.end(SpanStatus.SUCCESS)
        
        assert span.status == SpanStatus.SUCCESS
        assert span.end_time is not None

    def test_span_duration(self):
        """Test span duration calculation."""
        span = Span(span_id="s1", trace_id="t1", name="test")
        
        # No duration before end
        assert span.duration_ms is None
        
        span.end()
        
        # Duration after end
        assert span.duration_ms is not None
        assert span.duration_ms >= 0

    def test_span_to_dict(self):
        """Test span serialization."""
        span = Span(
            span_id="span_123",
            trace_id="trace_456",
            name="test-span",
            type=SpanType.LLM,
        )
        span.set_model("gpt-4")
        span.set_tokens(prompt=100, completion=50)
        span.end()
        
        data = span.to_dict()
        
        assert data["span_id"] == "span_123"
        assert data["trace_id"] == "trace_456"
        assert data["name"] == "test-span"
        assert data["type"] == "llm"
        assert data["model"] == "gpt-4"
        assert data["prompt_tokens"] == 100

    def test_span_with_events(self):
        """Test span with events."""
        span = Span(span_id="s1", trace_id="t1", name="test")
        event = Event(
            event_id="e1",
            span_id="s1",
            trace_id="t1",
            name="test-event",
        )
        
        span.add_event(event)
        
        assert len(span.events) == 1
        assert span.events[0].name == "test-event"


class TestTrace:
    """Tests for Trace type."""

    def test_trace_creation(self):
        """Test basic trace creation."""
        trace = Trace(
            trace_id="trace_123",
            name="test-trace",
            user_id="user_456",
        )
        
        assert trace.trace_id == "trace_123"
        assert trace.name == "test-trace"
        assert trace.user_id == "user_456"

    def test_trace_add_span(self):
        """Test adding spans to trace."""
        trace = Trace(trace_id="t1", name="test")
        span = Span(span_id="s1", trace_id="t1", name="child")
        
        trace.add_span(span)
        
        assert len(trace.spans) == 1
        assert trace.spans[0].name == "child"

    def test_trace_end(self):
        """Test ending a trace."""
        trace = Trace(trace_id="t1", name="test")
        
        trace.end()
        
        assert trace.end_time is not None

    def test_trace_duration(self):
        """Test trace duration calculation."""
        trace = Trace(trace_id="t1", name="test")
        
        assert trace.duration_ms is None
        
        trace.end()
        
        assert trace.duration_ms is not None
        assert trace.duration_ms >= 0

    def test_trace_to_dict(self):
        """Test trace serialization."""
        trace = Trace(
            trace_id="trace_123",
            name="test-trace",
            user_id="user_456",
            metadata={"key": "value"},
        )
        
        data = trace.to_dict()
        
        assert data["trace_id"] == "trace_123"
        assert data["name"] == "test-trace"
        assert data["user_id"] == "user_456"
        assert data["metadata"] == {"key": "value"}


class TestEvent:
    """Tests for Event type."""

    def test_event_creation(self):
        """Test basic event creation."""
        event = Event(
            event_id="evt_123",
            span_id="span_456",
            trace_id="trace_789",
            name="test-event",
        )
        
        assert event.event_id == "evt_123"
        assert event.name == "test-event"
        assert event.type == EventType.LOG
        assert event.level == EventLevel.INFO

    def test_event_with_message(self):
        """Test event with message and attributes."""
        event = Event(
            event_id="e1",
            span_id="s1",
            trace_id="t1",
            name="cache-miss",
            type=EventType.METRIC,
            level=EventLevel.WARNING,
            message="Cache miss for key",
            attributes={"key": "user_123"},
        )
        
        assert event.message == "Cache miss for key"
        assert event.attributes == {"key": "user_123"}
        assert event.type == EventType.METRIC
        assert event.level == EventLevel.WARNING

    def test_event_to_dict(self):
        """Test event serialization."""
        event = Event(
            event_id="evt_123",
            span_id="span_456",
            trace_id="trace_789",
            name="test-event",
            message="Test message",
        )
        
        data = event.to_dict()
        
        assert data["event_id"] == "evt_123"
        assert data["name"] == "test-event"
        assert data["message"] == "Test message"


class TestEnums:
    """Tests for enum types."""

    def test_span_type_values(self):
        """Test SpanType enum values."""
        assert SpanType.LLM.value == "llm"
        assert SpanType.TOOL.value == "tool"
        assert SpanType.RETRIEVAL.value == "retrieval"
        assert SpanType.CUSTOM.value == "custom"

    def test_span_status_values(self):
        """Test SpanStatus enum values."""
        assert SpanStatus.PENDING.value == "pending"
        assert SpanStatus.RUNNING.value == "running"
        assert SpanStatus.SUCCESS.value == "success"
        assert SpanStatus.ERROR.value == "error"

    def test_event_type_values(self):
        """Test EventType enum values."""
        assert EventType.LOG.value == "log"
        assert EventType.METRIC.value == "metric"
        assert EventType.ERROR.value == "error"

    def test_event_level_values(self):
        """Test EventLevel enum values."""
        assert EventLevel.DEBUG.value == "debug"
        assert EventLevel.INFO.value == "info"
        assert EventLevel.WARNING.value == "warning"
        assert EventLevel.ERROR.value == "error"
        assert EventLevel.CRITICAL.value == "critical"

