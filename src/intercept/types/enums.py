"""Enumerations for the Intercept SDK."""

from enum import Enum


class SpanType(str, Enum):
    """Types of spans that can be created."""

    LLM = "llm"
    TOOL = "tool"
    RETRIEVAL = "retrieval"
    EMBEDDING = "embedding"
    AGENT = "agent"
    CHAIN = "chain"
    CUSTOM = "custom"


class SpanStatus(str, Enum):
    """Status of a span execution."""

    PENDING = "pending"
    RUNNING = "running"
    SUCCESS = "success"
    ERROR = "error"


class EventType(str, Enum):
    """Types of events that can be logged."""

    LOG = "log"
    METRIC = "metric"
    ERROR = "error"
    CUSTOM = "custom"


class EventLevel(str, Enum):
    """Severity levels for events."""

    DEBUG = "debug"
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"

