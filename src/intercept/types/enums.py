"""Enumerations for the Intercept SDK."""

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

    # MCP types (Phase 3.5)
    MCP = "mcp"                    # Generic MCP operation
    MCP_TOOL = "mcp_tool"          # MCP tool invocation
    MCP_RESOURCE = "mcp_resource"  # MCP resource access
    MCP_PROMPT = "mcp_prompt"      # MCP prompt retrieval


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

