"""Trace type definitions."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field

from .span import Span


class Trace(BaseModel):
    """Represents a trace containing multiple spans."""

    trace_id: str = Field(..., description="Unique trace identifier")
    name: str = Field(..., description="Trace name")
    user_id: str | None = Field(default=None, description="User identifier")
    session_id: str | None = Field(default=None, description="Session identifier")
    project_id: str | None = Field(default=None, description="Project identifier")
    environment: str | None = Field(default=None, description="Environment name")
    release: str | None = Field(default=None, description="Release version")
    metadata: dict[str, Any] = Field(default_factory=dict, description="Trace metadata")
    tags: list[str] = Field(default_factory=list, description="Trace tags")
    start_time: datetime = Field(default_factory=datetime.utcnow, description="Trace start time")
    end_time: datetime | None = Field(default=None, description="Trace end time")
    spans: list[Span] = Field(default_factory=list, description="Spans in this trace")

    model_config = {"use_enum_values": True}

    def add_span(self, span: Span) -> None:
        """Add a span to this trace."""
        self.spans.append(span)

    def end(self) -> None:
        """Mark the trace as ended."""
        self.end_time = datetime.utcnow()

    @property
    def duration_ms(self) -> float | None:
        """Calculate trace duration in milliseconds."""
        if self.end_time is None:
            return None
        delta = self.end_time - self.start_time
        return delta.total_seconds() * 1000

    @property
    def root_span(self) -> Span | None:
        """Get the root span of this trace."""
        for span in self.spans:
            if span.parent_span_id is None:
                return span
        return None

    def to_dict(self) -> dict[str, Any]:
        """Convert trace to dictionary for serialization."""
        return {
            "trace_id": self.trace_id,
            "name": self.name,
            "user_id": self.user_id,
            "session_id": self.session_id,
            "project_id": self.project_id,
            "environment": self.environment,
            "release": self.release,
            "metadata": self.metadata,
            "tags": self.tags,
            "start_time": self.start_time.isoformat(),
            "end_time": self.end_time.isoformat() if self.end_time else None,
            "spans": [s.to_dict() for s in self.spans],
        }

