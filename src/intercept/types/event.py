"""Event type definitions."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field

from .enums import EventLevel, EventType


class Event(BaseModel):
    """Represents an event within a span."""

    event_id: str = Field(..., description="Unique event identifier")
    span_id: str = Field(..., description="Parent span ID")
    trace_id: str = Field(..., description="Parent trace ID")
    name: str = Field(..., description="Event name")
    type: EventType = Field(default=EventType.LOG, description="Event type")
    level: EventLevel = Field(default=EventLevel.INFO, description="Event severity level")
    message: str | None = Field(default=None, description="Event message")
    attributes: dict[str, Any] = Field(default_factory=dict, description="Event attributes")
    timestamp: datetime = Field(default_factory=datetime.utcnow, description="Event timestamp")

    model_config = {"use_enum_values": True}

    def to_dict(self) -> dict[str, Any]:
        """Convert event to dictionary for serialization."""
        # Get string values for enums
        event_type = self.type.value if hasattr(self.type, "value") else self.type
        level = self.level.value if hasattr(self.level, "value") else self.level
        
        return {
            "event_id": self.event_id,
            "span_id": self.span_id,
            "trace_id": self.trace_id,
            "name": self.name,
            "type": event_type,
            "level": level,
            "message": self.message,
            "attributes": self.attributes,
            "timestamp": self.timestamp.isoformat(),
        }

