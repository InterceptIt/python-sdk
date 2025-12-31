"""Anthropic integration for automatic tracing."""

from __future__ import annotations

import functools
import logging
from typing import Any, Callable

from .._context import get_current_span, set_current_span
from .._utils import safe_serialize
from ..types import SpanStatus, SpanType

logger = logging.getLogger("intercept")

# Track if we've already patched
_patched = False

# Anthropic pricing (approximate, per 1K tokens)
ANTHROPIC_PRICING = {
    "claude-3-opus": {"input": 0.015, "output": 0.075},
    "claude-3-sonnet": {"input": 0.003, "output": 0.015},
    "claude-3-haiku": {"input": 0.00025, "output": 0.00125},
    "claude-3-5-sonnet": {"input": 0.003, "output": 0.015},
    "claude-2": {"input": 0.008, "output": 0.024},
    "claude-2.1": {"input": 0.008, "output": 0.024},
    "claude-instant": {"input": 0.0008, "output": 0.0024},
}


def _calculate_cost(model: str, input_tokens: int, output_tokens: int) -> float | None:
    """Calculate the cost of an Anthropic API call.
    
    Args:
        model: Model name
        input_tokens: Number of input tokens
        output_tokens: Number of output tokens
    
    Returns:
        Estimated cost in USD, or None if unknown model
    """
    pricing = None
    for model_prefix, price in ANTHROPIC_PRICING.items():
        if model.startswith(model_prefix):
            pricing = price
            break
    
    if pricing is None:
        return None
    
    input_cost = (input_tokens / 1000) * pricing["input"]
    output_cost = (output_tokens / 1000) * pricing["output"]
    return input_cost + output_cost


def _wrap_messages_create(original: Callable[..., Any]) -> Callable[..., Any]:
    """Wrap the messages.create method."""
    
    @functools.wraps(original)
    def wrapper(*args: Any, **kwargs: Any) -> Any:
        from .._client import InterceptClient
        
        client = InterceptClient.get_instance()
        if client is None or not client.is_enabled():
            return original(*args, **kwargs)
        
        model = kwargs.get("model", "unknown")
        messages = kwargs.get("messages", [])
        
        span = client.tracer.create_span(
            name="anthropic.messages.create",
            span_type=SpanType.LLM,
            metadata={"provider": "anthropic"},
        )
        span.set_model(model)
        
        previous_span = get_current_span()
        set_current_span(span)
        
        try:
            span.set_input({
                "model": model,
                "messages": safe_serialize(messages),
                "system": kwargs.get("system"),
                "max_tokens": kwargs.get("max_tokens"),
                **{k: safe_serialize(v) for k, v in kwargs.items() 
                   if k not in ("messages", "model", "system", "max_tokens")},
            })
            
            response = original(*args, **kwargs)
            
            # Extract usage info
            if hasattr(response, "usage") and response.usage:
                input_tokens = getattr(response.usage, "input_tokens", 0)
                output_tokens = getattr(response.usage, "output_tokens", 0)
                span.set_tokens(
                    prompt=input_tokens,
                    completion=output_tokens,
                    total=input_tokens + output_tokens,
                )
                
                cost = _calculate_cost(model, input_tokens, output_tokens)
                if cost is not None:
                    span.set_cost(cost)
            
            # Capture output
            output_data: dict[str, Any] = {
                "id": getattr(response, "id", None),
                "model": getattr(response, "model", model),
                "stop_reason": getattr(response, "stop_reason", None),
            }
            
            if hasattr(response, "content") and response.content:
                output_data["content"] = [
                    {
                        "type": getattr(block, "type", "text"),
                        "text": getattr(block, "text", str(block)),
                    }
                    for block in response.content
                ]
            
            span.set_output(output_data)
            client.tracer.end_span(span, SpanStatus.SUCCESS)
            return response
            
        except Exception as e:
            span.set_error(
                error_type=type(e).__name__,
                error_message=str(e),
            )
            client.tracer.end_span(span, SpanStatus.ERROR)
            raise
            
        finally:
            set_current_span(previous_span)
    
    return wrapper


def _wrap_messages_create_async(original: Callable[..., Any]) -> Callable[..., Any]:
    """Wrap the async messages.create method."""
    
    @functools.wraps(original)
    async def wrapper(*args: Any, **kwargs: Any) -> Any:
        from .._client import InterceptClient
        
        client = InterceptClient.get_instance()
        if client is None or not client.is_enabled():
            return await original(*args, **kwargs)
        
        model = kwargs.get("model", "unknown")
        messages = kwargs.get("messages", [])
        
        span = client.tracer.create_span(
            name="anthropic.messages.create",
            span_type=SpanType.LLM,
            metadata={"provider": "anthropic"},
        )
        span.set_model(model)
        
        previous_span = get_current_span()
        set_current_span(span)
        
        try:
            span.set_input({
                "model": model,
                "messages": safe_serialize(messages),
                "system": kwargs.get("system"),
                "max_tokens": kwargs.get("max_tokens"),
                **{k: safe_serialize(v) for k, v in kwargs.items() 
                   if k not in ("messages", "model", "system", "max_tokens")},
            })
            
            response = await original(*args, **kwargs)
            
            if hasattr(response, "usage") and response.usage:
                input_tokens = getattr(response.usage, "input_tokens", 0)
                output_tokens = getattr(response.usage, "output_tokens", 0)
                span.set_tokens(
                    prompt=input_tokens,
                    completion=output_tokens,
                    total=input_tokens + output_tokens,
                )
                
                cost = _calculate_cost(model, input_tokens, output_tokens)
                if cost is not None:
                    span.set_cost(cost)
            
            output_data: dict[str, Any] = {
                "id": getattr(response, "id", None),
                "model": getattr(response, "model", model),
                "stop_reason": getattr(response, "stop_reason", None),
            }
            
            if hasattr(response, "content") and response.content:
                output_data["content"] = [
                    {
                        "type": getattr(block, "type", "text"),
                        "text": getattr(block, "text", str(block)),
                    }
                    for block in response.content
                ]
            
            span.set_output(output_data)
            client.tracer.end_span(span, SpanStatus.SUCCESS)
            return response
            
        except Exception as e:
            span.set_error(
                error_type=type(e).__name__,
                error_message=str(e),
            )
            client.tracer.end_span(span, SpanStatus.ERROR)
            raise
            
        finally:
            set_current_span(previous_span)
    
    return wrapper


def patch_anthropic() -> bool:
    """Patch the Anthropic library for automatic tracing.
    
    Call this after importing anthropic and before making any API calls.
    
    Returns:
        True if patching was successful, False otherwise
    """
    global _patched
    
    if _patched:
        logger.debug("Anthropic already patched")
        return True
    
    try:
        import anthropic
        
        # Patch synchronous client
        if hasattr(anthropic, "Anthropic"):
            original_init = anthropic.Anthropic.__init__
            
            @functools.wraps(original_init)
            def patched_init(self: Any, *args: Any, **kwargs: Any) -> None:
                original_init(self, *args, **kwargs)
                if hasattr(self, "messages"):
                    original_create = self.messages.create
                    self.messages.create = _wrap_messages_create(original_create)
            
            anthropic.Anthropic.__init__ = patched_init
        
        # Patch async client
        if hasattr(anthropic, "AsyncAnthropic"):
            original_async_init = anthropic.AsyncAnthropic.__init__
            
            @functools.wraps(original_async_init)
            def patched_async_init(self: Any, *args: Any, **kwargs: Any) -> None:
                original_async_init(self, *args, **kwargs)
                if hasattr(self, "messages"):
                    original_create = self.messages.create
                    self.messages.create = _wrap_messages_create_async(original_create)
            
            anthropic.AsyncAnthropic.__init__ = patched_async_init
        
        _patched = True
        logger.info("Anthropic patched successfully")
        return True
        
    except ImportError:
        logger.warning("Anthropic library not installed, skipping patch")
        return False
    except Exception as e:
        logger.error(f"Failed to patch Anthropic: {e}")
        return False


def unpatch_anthropic() -> None:
    """Remove Anthropic patches (mainly for testing)."""
    global _patched
    _patched = False

