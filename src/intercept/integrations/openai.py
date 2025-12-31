"""OpenAI integration for automatic tracing."""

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

# OpenAI pricing (approximate, per 1K tokens)
OPENAI_PRICING = {
    "gpt-4": {"input": 0.03, "output": 0.06},
    "gpt-4-turbo": {"input": 0.01, "output": 0.03},
    "gpt-4-turbo-preview": {"input": 0.01, "output": 0.03},
    "gpt-4o": {"input": 0.005, "output": 0.015},
    "gpt-4o-mini": {"input": 0.00015, "output": 0.0006},
    "gpt-3.5-turbo": {"input": 0.0005, "output": 0.0015},
    "gpt-3.5-turbo-16k": {"input": 0.003, "output": 0.004},
}


def _calculate_cost(model: str, prompt_tokens: int, completion_tokens: int) -> float | None:
    """Calculate the cost of an OpenAI API call.
    
    Args:
        model: Model name
        prompt_tokens: Number of prompt tokens
        completion_tokens: Number of completion tokens
    
    Returns:
        Estimated cost in USD, or None if unknown model
    """
    # Find matching pricing (handle versioned model names)
    pricing = None
    for model_prefix, price in OPENAI_PRICING.items():
        if model.startswith(model_prefix):
            pricing = price
            break
    
    if pricing is None:
        return None
    
    input_cost = (prompt_tokens / 1000) * pricing["input"]
    output_cost = (completion_tokens / 1000) * pricing["output"]
    return input_cost + output_cost


def _wrap_create(original: Callable[..., Any]) -> Callable[..., Any]:
    """Wrap the chat.completions.create method."""
    
    @functools.wraps(original)
    def wrapper(*args: Any, **kwargs: Any) -> Any:
        from .._client import InterceptClient
        
        client = InterceptClient.get_instance()
        if client is None or not client.is_enabled():
            return original(*args, **kwargs)
        
        # Extract request info
        model = kwargs.get("model", "unknown")
        messages = kwargs.get("messages", [])
        
        # Create span
        span = client.tracer.create_span(
            name=f"openai.chat.completions.create",
            span_type=SpanType.LLM,
            metadata={"provider": "openai"},
        )
        span.set_model(model)
        
        previous_span = get_current_span()
        set_current_span(span)
        
        try:
            # Capture input
            span.set_input({
                "model": model,
                "messages": safe_serialize(messages),
                **{k: safe_serialize(v) for k, v in kwargs.items() if k not in ("messages", "model")},
            })
            
            # Call original
            response = original(*args, **kwargs)
            
            # Extract response info
            if hasattr(response, "usage") and response.usage:
                span.set_tokens(
                    prompt=response.usage.prompt_tokens,
                    completion=response.usage.completion_tokens,
                    total=response.usage.total_tokens,
                )
                
                cost = _calculate_cost(
                    model,
                    response.usage.prompt_tokens,
                    response.usage.completion_tokens,
                )
                if cost is not None:
                    span.set_cost(cost)
            
            # Capture output
            if hasattr(response, "choices") and response.choices:
                output_data = {
                    "id": getattr(response, "id", None),
                    "model": getattr(response, "model", model),
                    "choices": [
                        {
                            "index": c.index,
                            "message": {
                                "role": c.message.role,
                                "content": c.message.content,
                            } if hasattr(c, "message") else None,
                            "finish_reason": getattr(c, "finish_reason", None),
                        }
                        for c in response.choices
                    ],
                }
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


def _wrap_create_async(original: Callable[..., Any]) -> Callable[..., Any]:
    """Wrap the async chat.completions.create method."""
    
    @functools.wraps(original)
    async def wrapper(*args: Any, **kwargs: Any) -> Any:
        from .._client import InterceptClient
        
        client = InterceptClient.get_instance()
        if client is None or not client.is_enabled():
            return await original(*args, **kwargs)
        
        model = kwargs.get("model", "unknown")
        messages = kwargs.get("messages", [])
        
        span = client.tracer.create_span(
            name=f"openai.chat.completions.create",
            span_type=SpanType.LLM,
            metadata={"provider": "openai"},
        )
        span.set_model(model)
        
        previous_span = get_current_span()
        set_current_span(span)
        
        try:
            span.set_input({
                "model": model,
                "messages": safe_serialize(messages),
                **{k: safe_serialize(v) for k, v in kwargs.items() if k not in ("messages", "model")},
            })
            
            response = await original(*args, **kwargs)
            
            if hasattr(response, "usage") and response.usage:
                span.set_tokens(
                    prompt=response.usage.prompt_tokens,
                    completion=response.usage.completion_tokens,
                    total=response.usage.total_tokens,
                )
                
                cost = _calculate_cost(
                    model,
                    response.usage.prompt_tokens,
                    response.usage.completion_tokens,
                )
                if cost is not None:
                    span.set_cost(cost)
            
            if hasattr(response, "choices") and response.choices:
                output_data = {
                    "id": getattr(response, "id", None),
                    "model": getattr(response, "model", model),
                    "choices": [
                        {
                            "index": c.index,
                            "message": {
                                "role": c.message.role,
                                "content": c.message.content,
                            } if hasattr(c, "message") else None,
                            "finish_reason": getattr(c, "finish_reason", None),
                        }
                        for c in response.choices
                    ],
                }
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


def patch_openai() -> bool:
    """Patch the OpenAI library for automatic tracing.
    
    Call this after importing openai and before making any API calls.
    
    Returns:
        True if patching was successful, False otherwise
    """
    global _patched
    
    if _patched:
        logger.debug("OpenAI already patched")
        return True
    
    try:
        import openai
        
        # Patch synchronous client
        if hasattr(openai, "OpenAI"):
            original_init = openai.OpenAI.__init__
            
            @functools.wraps(original_init)
            def patched_init(self: Any, *args: Any, **kwargs: Any) -> None:
                original_init(self, *args, **kwargs)
                # Wrap chat.completions.create
                if hasattr(self, "chat") and hasattr(self.chat, "completions"):
                    original_create = self.chat.completions.create
                    self.chat.completions.create = _wrap_create(original_create)
            
            openai.OpenAI.__init__ = patched_init
        
        # Patch async client
        if hasattr(openai, "AsyncOpenAI"):
            original_async_init = openai.AsyncOpenAI.__init__
            
            @functools.wraps(original_async_init)
            def patched_async_init(self: Any, *args: Any, **kwargs: Any) -> None:
                original_async_init(self, *args, **kwargs)
                if hasattr(self, "chat") and hasattr(self.chat, "completions"):
                    original_create = self.chat.completions.create
                    self.chat.completions.create = _wrap_create_async(original_create)
            
            openai.AsyncOpenAI.__init__ = patched_async_init
        
        _patched = True
        logger.info("OpenAI patched successfully")
        return True
        
    except ImportError:
        logger.warning("OpenAI library not installed, skipping patch")
        return False
    except Exception as e:
        logger.error(f"Failed to patch OpenAI: {e}")
        return False


def unpatch_openai() -> None:
    """Remove OpenAI patches (mainly for testing)."""
    global _patched
    _patched = False
    # Note: This doesn't actually restore the original methods,
    # would need to store references to do that properly

