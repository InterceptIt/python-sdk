"""JSON serialization for the Intercept SDK."""

from __future__ import annotations

import json
from datetime import datetime
from typing import Any

from ._utils import safe_serialize


class InterceptEncoder(json.JSONEncoder):
    """Custom JSON encoder for Intercept types."""

    def default(self, obj: Any) -> Any:
        """Encode special types to JSON-serializable format."""
        if isinstance(obj, datetime):
            return obj.isoformat()
        if hasattr(obj, "to_dict"):
            return obj.to_dict()
        if hasattr(obj, "__dict__"):
            return obj.__dict__
        return super().default(obj)


def serialize_for_api(data: Any) -> str:
    """Serialize data for API transmission.
    
    Args:
        data: Data to serialize
    
    Returns:
        JSON string
    """
    safe_data = safe_serialize(data)
    return json.dumps(safe_data, cls=InterceptEncoder, separators=(",", ":"))


def serialize_trace_batch(traces: list[Any]) -> str:
    """Serialize a batch of traces for API transmission.
    
    Args:
        traces: List of trace objects
    
    Returns:
        JSON string of the batch
    """
    batch_data = []
    for trace in traces:
        if hasattr(trace, "to_dict"):
            batch_data.append(trace.to_dict())
        else:
            batch_data.append(safe_serialize(trace))
    
    return json.dumps(batch_data, cls=InterceptEncoder, separators=(",", ":"))


def serialize_span_batch(spans: list[Any]) -> str:
    """Serialize a batch of spans for API transmission.
    
    Args:
        spans: List of span objects
    
    Returns:
        JSON string of the batch
    """
    batch_data = []
    for span in spans:
        if hasattr(span, "to_dict"):
            batch_data.append(span.to_dict())
        else:
            batch_data.append(safe_serialize(span))
    
    return json.dumps(batch_data, cls=InterceptEncoder, separators=(",", ":"))


def deserialize_response(data: str) -> dict[str, Any]:
    """Deserialize API response.
    
    Args:
        data: JSON string from API
    
    Returns:
        Parsed dictionary
    """
    return json.loads(data)

