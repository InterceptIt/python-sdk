"""Span type definitions."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field

from .enums import SpanStatus, SpanType
from .event import Event


class Span(BaseModel):
    """Represents a span within a trace."""

    span_id: str = Field(..., description="Unique span identifier")
    trace_id: str = Field(..., description="Parent trace ID")
    session_id: str | None = Field(default=None, description="Session ID for grouping traces")
    parent_span_id: str | None = Field(default=None, description="Parent span ID if nested")
    depth: int = Field(default=0, description="Nesting depth (0 for root spans)")
    name: str = Field(..., description="Span name")
    type: SpanType = Field(default=SpanType.CUSTOM, description="Span type")
    status: SpanStatus = Field(default=SpanStatus.PENDING, description="Span status")
    start_time: datetime = Field(default_factory=datetime.utcnow, description="Start timestamp")
    end_time: datetime | None = Field(default=None, description="End timestamp")
    input: Any | None = Field(default=None, description="Input data")
    output: Any | None = Field(default=None, description="Output data")
    metadata: dict[str, Any] = Field(default_factory=dict, description="Span metadata")
    tags: list[str] = Field(default_factory=list, description="Span tags")
    events: list[Event] = Field(default_factory=list, description="Events within this span")

    # LLM-specific fields
    model: str | None = Field(default=None, description="Model name for LLM spans")
    prompt_tokens: int | None = Field(default=None, description="Prompt token count")
    completion_tokens: int | None = Field(default=None, description="Completion token count")
    total_tokens: int | None = Field(default=None, description="Total token count")
    cost: float | None = Field(default=None, description="Cost in USD")

    # Error fields
    error_type: str | None = Field(default=None, description="Exception type if error")
    error_message: str | None = Field(default=None, description="Error message")
    error_stacktrace: str | None = Field(default=None, description="Error stacktrace")

    model_config = {"use_enum_values": True}

    def set_input(self, value: Any) -> None:
        """Set input data for the span."""
        self.input = value

    def set_output(self, value: Any) -> None:
        """Set output data for the span."""
        self.output = value

    def set_model(self, model: str) -> None:
        """Set the model name for LLM spans."""
        self.model = model

    def set_tokens(
        self,
        prompt: int | None = None,
        completion: int | None = None,
        total: int | None = None,
    ) -> None:
        """Set token counts for LLM spans."""
        if prompt is not None:
            self.prompt_tokens = prompt
        if completion is not None:
            self.completion_tokens = completion
        if total is not None:
            self.total_tokens = total
        elif prompt is not None and completion is not None:
            self.total_tokens = prompt + completion

    def set_cost(self, cost: float) -> None:
        """Set the cost for LLM spans."""
        self.cost = cost

    def set_error(
        self,
        error_type: str,
        error_message: str,
        stacktrace: str | None = None,
    ) -> None:
        """Record an error on the span."""
        self.status = SpanStatus.ERROR
        self.error_type = error_type
        self.error_message = error_message
        self.error_stacktrace = stacktrace

    def add_event(self, event: Event) -> None:
        """Add an event to this span."""
        self.events.append(event)

    def end(self, status: SpanStatus = SpanStatus.SUCCESS) -> None:
        """End the span with a final status."""
        self.end_time = datetime.utcnow()
        if self.status not in (SpanStatus.ERROR,):
            self.status = status

    @property
    def duration_ms(self) -> float | None:
        """Calculate span duration in milliseconds."""
        if self.end_time is None:
            return None
        delta = self.end_time - self.start_time
        return delta.total_seconds() * 1000

    def _iso_utc(self, dt: datetime) -> str:
        """Format datetime as ISO 8601 with Z so server interprets as UTC (fixes display time)."""
        s = dt.isoformat()
        if dt.tzinfo is not None:
            return s
        return s + "Z"

    def to_dict(self) -> dict[str, Any]:
        """Convert span to dictionary for serialization."""
        # Get string values for enums
        span_type = self.type.value if hasattr(self.type, "value") else self.type
        status = self.status.value if hasattr(self.status, "value") else self.status

        data: dict[str, Any] = {
            "span_id": self.span_id,
            "trace_id": self.trace_id,
            "session_id": self.session_id,
            "parent_span_id": self.parent_span_id,
            "depth": self.depth,
            "name": self.name,
            "type": span_type,
            "status": status,
            "start_time": self._iso_utc(self.start_time),
            "end_time": self._iso_utc(self.end_time) if self.end_time else None,
            "input": self.input,
            "output": self.output,
            "metadata": self.metadata,
            "tags": self.tags,
            "events": [e.to_dict() for e in self.events],
        }

        # Add optional fields if set
        if self.model:
            data["model"] = self.model
        if self.prompt_tokens is not None:
            data["prompt_tokens"] = self.prompt_tokens
        if self.completion_tokens is not None:
            data["completion_tokens"] = self.completion_tokens
        if self.total_tokens is not None:
            data["total_tokens"] = self.total_tokens
        if self.cost is not None:
            data["cost"] = self.cost
        if self.error_type:
            data["error"] = {
                "type": self.error_type,
                "message": self.error_message,
                "stacktrace": self.error_stacktrace,
            }

        return data

