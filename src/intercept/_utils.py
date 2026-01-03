"""Utility functions for the Intercept SDK."""

from __future__ import annotations

import secrets
import uuid
import string
from datetime import datetime
from typing import Any


def generate_id(prefix: str = "") -> str:
    """Generate a unique identifier with optional prefix.
    
    Args:
        prefix: Optional prefix for the ID (e.g., 'trace_', 'span_')
    
    Returns:
        A unique identifier string
    """
    chars = string.ascii_lowercase + string.digits
    random_part = "".join(secrets.choice(chars) for _ in range(16))
    if prefix:
        return f"{prefix}{random_part}"
    return random_part


def generate_trace_id() -> str:
    """Generate a unique trace identifier (UUID format for database compatibility)."""
    return str(uuid.uuid4())


def generate_span_id() -> str:
    """Generate a unique span identifier (UUID format for database compatibility)."""
    return str(uuid.uuid4())


def generate_event_id() -> str:
    """Generate a unique event identifier."""
    return generate_id("evt_")


def generate_session_id() -> str:
    """Generate a unique session identifier (UUID format for database compatibility)."""
    return str(uuid.uuid4())


def now_iso() -> str:
    """Get current UTC time as ISO format string."""
    return datetime.utcnow().isoformat()


def safe_serialize(obj: Any, max_depth: int = 10) -> Any:
    """Safely serialize an object for JSON encoding.
    
    Handles common Python types and gracefully degrades for unknown types.
    
    Args:
        obj: Object to serialize
        max_depth: Maximum recursion depth
    
    Returns:
        JSON-serializable representation of the object
    """
    if max_depth <= 0:
        return "<max depth exceeded>"

    if obj is None:
        return None
    if isinstance(obj, (bool, int, float, str)):
        return obj
    if isinstance(obj, bytes):
        try:
            return obj.decode("utf-8")
        except UnicodeDecodeError:
            return f"<bytes: {len(obj)} bytes>"
    if isinstance(obj, datetime):
        return obj.isoformat()
    if isinstance(obj, (list, tuple)):
        return [safe_serialize(item, max_depth - 1) for item in obj]
    if isinstance(obj, dict):
        return {
            str(k): safe_serialize(v, max_depth - 1)
            for k, v in obj.items()
        }
    if hasattr(obj, "to_dict"):
        return safe_serialize(obj.to_dict(), max_depth - 1)
    if hasattr(obj, "__dict__"):
        return safe_serialize(obj.__dict__, max_depth - 1)
    
    # Fallback: convert to string representation
    try:
        return str(obj)
    except Exception:
        return f"<{type(obj).__name__}>"


def truncate_string(s: str, max_length: int = 10000) -> str:
    """Truncate a string to a maximum length.
    
    Args:
        s: String to truncate
        max_length: Maximum length
    
    Returns:
        Truncated string with ellipsis if truncated
    """
    if len(s) <= max_length:
        return s
    return s[:max_length - 3] + "..."


def get_function_name(func: Any) -> str:
    """Get a descriptive name for a function.
    
    Args:
        func: Function to get name for
    
    Returns:
        Function name string
    """
    if hasattr(func, "__qualname__"):
        return func.__qualname__
    if hasattr(func, "__name__"):
        return func.__name__
    return str(func)

