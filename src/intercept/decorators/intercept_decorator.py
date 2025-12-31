"""The @intercept decorator for automatic function tracing."""

from __future__ import annotations

import asyncio
import functools
import inspect
import traceback
from typing import Any, Callable, ParamSpec, TypeVar, overload

from .._context import get_current_span, set_current_span
from .._utils import get_function_name, safe_serialize
from ..types import SpanStatus, SpanType

P = ParamSpec("P")
R = TypeVar("R")


class InterceptDecorator:
    """Decorator class for tracing function execution."""

    def __init__(
        self,
        name: str | None = None,
        type: SpanType | str = SpanType.CUSTOM,
        capture_input: bool = True,
        capture_output: bool = True,
        capture_error: bool = True,
        metadata: dict[str, Any] | None = None,
        tags: list[str] | None = None,
        sample_rate: float | None = None,
    ) -> None:
        """Initialize the decorator.
        
        Args:
            name: Custom span name (defaults to function name)
            type: Span type
            capture_input: Whether to capture function arguments
            capture_output: Whether to capture return value
            capture_error: Whether to capture exceptions
            metadata: Static metadata to add to span
            tags: Tags to add to span
            sample_rate: Override the default sample rate
        """
        self.name = name
        self.type = type
        self.capture_input = capture_input
        self.capture_output = capture_output
        self.capture_error = capture_error
        self.metadata = metadata or {}
        self.tags = tags or []
        self.sample_rate = sample_rate

    def __call__(self, func: Callable[P, R]) -> Callable[P, R]:
        """Wrap the function with tracing.
        
        Args:
            func: Function to wrap
        
        Returns:
            Wrapped function
        """
        # Determine span name
        span_name = self.name or get_function_name(func)
        
        if asyncio.iscoroutinefunction(func):
            return self._wrap_async(func, span_name)
        elif inspect.isgeneratorfunction(func):
            return self._wrap_generator(func, span_name)
        elif inspect.isasyncgenfunction(func):
            return self._wrap_async_generator(func, span_name)
        else:
            return self._wrap_sync(func, span_name)

    def _wrap_sync(
        self, func: Callable[P, R], span_name: str
    ) -> Callable[P, R]:
        """Wrap a synchronous function."""

        @functools.wraps(func)
        def wrapper(*args: P.args, **kwargs: P.kwargs) -> R:
            # Import here to avoid circular imports
            from .._client import InterceptClient

            client = InterceptClient.get_instance()
            if client is None or not client.is_enabled():
                return func(*args, **kwargs)

            # Check sampling
            if not client.sampler.should_sample(
                name=span_name,
                span_type=self.type if isinstance(self.type, str) else self.type.value,
                metadata=self.metadata,
                override_rate=self.sample_rate,
            ):
                return func(*args, **kwargs)

            # Create span
            span = client.tracer.create_span(
                name=span_name,
                span_type=self.type,
                metadata=self.metadata.copy(),
                tags=self.tags.copy(),
            )

            # Set as current span
            previous_span = get_current_span()
            set_current_span(span)

            try:
                # Capture input
                if self.capture_input:
                    span.set_input(self._serialize_args(func, args, kwargs))

                # Execute function
                result = func(*args, **kwargs)

                # Capture output
                if self.capture_output:
                    span.set_output(safe_serialize(result))

                # End span successfully
                client.tracer.end_span(span, SpanStatus.SUCCESS)
                return result

            except Exception as e:
                # Capture error
                if self.capture_error:
                    span.set_error(
                        error_type=type(e).__name__,
                        error_message=str(e),
                        stacktrace=traceback.format_exc(),
                    )
                client.tracer.end_span(span, SpanStatus.ERROR)
                raise

            finally:
                set_current_span(previous_span)

        return wrapper

    def _wrap_async(
        self, func: Callable[P, R], span_name: str
    ) -> Callable[P, R]:
        """Wrap an async function."""

        @functools.wraps(func)
        async def wrapper(*args: P.args, **kwargs: P.kwargs) -> R:
            from .._client import InterceptClient

            client = InterceptClient.get_instance()
            if client is None or not client.is_enabled():
                return await func(*args, **kwargs)

            if not client.sampler.should_sample(
                name=span_name,
                span_type=self.type if isinstance(self.type, str) else self.type.value,
                metadata=self.metadata,
                override_rate=self.sample_rate,
            ):
                return await func(*args, **kwargs)

            span = client.tracer.create_span(
                name=span_name,
                span_type=self.type,
                metadata=self.metadata.copy(),
                tags=self.tags.copy(),
            )

            previous_span = get_current_span()
            set_current_span(span)

            try:
                if self.capture_input:
                    span.set_input(self._serialize_args(func, args, kwargs))

                result = await func(*args, **kwargs)

                if self.capture_output:
                    span.set_output(safe_serialize(result))

                client.tracer.end_span(span, SpanStatus.SUCCESS)
                return result

            except Exception as e:
                if self.capture_error:
                    span.set_error(
                        error_type=type(e).__name__,
                        error_message=str(e),
                        stacktrace=traceback.format_exc(),
                    )
                client.tracer.end_span(span, SpanStatus.ERROR)
                raise

            finally:
                set_current_span(previous_span)

        return wrapper

    def _wrap_generator(
        self, func: Callable[P, R], span_name: str
    ) -> Callable[P, R]:
        """Wrap a generator function."""

        @functools.wraps(func)
        def wrapper(*args: P.args, **kwargs: P.kwargs):
            from .._client import InterceptClient

            client = InterceptClient.get_instance()
            if client is None or not client.is_enabled():
                yield from func(*args, **kwargs)
                return

            if not client.sampler.should_sample(
                name=span_name,
                span_type=self.type if isinstance(self.type, str) else self.type.value,
                metadata=self.metadata,
                override_rate=self.sample_rate,
            ):
                yield from func(*args, **kwargs)
                return

            span = client.tracer.create_span(
                name=span_name,
                span_type=self.type,
                metadata=self.metadata.copy(),
                tags=self.tags.copy(),
            )

            previous_span = get_current_span()
            set_current_span(span)

            chunks: list[Any] = []
            try:
                if self.capture_input:
                    span.set_input(self._serialize_args(func, args, kwargs))

                for chunk in func(*args, **kwargs):
                    if self.capture_output:
                        chunks.append(chunk)
                    yield chunk

                if self.capture_output:
                    span.set_output(safe_serialize(chunks))

                client.tracer.end_span(span, SpanStatus.SUCCESS)

            except Exception as e:
                if self.capture_error:
                    span.set_error(
                        error_type=type(e).__name__,
                        error_message=str(e),
                        stacktrace=traceback.format_exc(),
                    )
                client.tracer.end_span(span, SpanStatus.ERROR)
                raise

            finally:
                set_current_span(previous_span)

        return wrapper

    def _wrap_async_generator(
        self, func: Callable[P, R], span_name: str
    ) -> Callable[P, R]:
        """Wrap an async generator function."""

        @functools.wraps(func)
        async def wrapper(*args: P.args, **kwargs: P.kwargs):
            from .._client import InterceptClient

            client = InterceptClient.get_instance()
            if client is None or not client.is_enabled():
                async for chunk in func(*args, **kwargs):
                    yield chunk
                return

            if not client.sampler.should_sample(
                name=span_name,
                span_type=self.type if isinstance(self.type, str) else self.type.value,
                metadata=self.metadata,
                override_rate=self.sample_rate,
            ):
                async for chunk in func(*args, **kwargs):
                    yield chunk
                return

            span = client.tracer.create_span(
                name=span_name,
                span_type=self.type,
                metadata=self.metadata.copy(),
                tags=self.tags.copy(),
            )

            previous_span = get_current_span()
            set_current_span(span)

            chunks: list[Any] = []
            try:
                if self.capture_input:
                    span.set_input(self._serialize_args(func, args, kwargs))

                async for chunk in func(*args, **kwargs):
                    if self.capture_output:
                        chunks.append(chunk)
                    yield chunk

                if self.capture_output:
                    span.set_output(safe_serialize(chunks))

                client.tracer.end_span(span, SpanStatus.SUCCESS)

            except Exception as e:
                if self.capture_error:
                    span.set_error(
                        error_type=type(e).__name__,
                        error_message=str(e),
                        stacktrace=traceback.format_exc(),
                    )
                client.tracer.end_span(span, SpanStatus.ERROR)
                raise

            finally:
                set_current_span(previous_span)

        return wrapper

    def _serialize_args(
        self,
        func: Callable[..., Any],
        args: tuple[Any, ...],
        kwargs: dict[str, Any],
    ) -> dict[str, Any]:
        """Serialize function arguments to a dictionary.
        
        Args:
            func: The function being called
            args: Positional arguments
            kwargs: Keyword arguments
        
        Returns:
            Dictionary of argument names to serialized values
        """
        try:
            sig = inspect.signature(func)
            params = list(sig.parameters.keys())
            
            result: dict[str, Any] = {}
            
            # Match positional args to param names
            for i, arg in enumerate(args):
                if i < len(params):
                    # Skip 'self' and 'cls' for methods
                    param_name = params[i]
                    if param_name not in ("self", "cls"):
                        result[param_name] = safe_serialize(arg)
                else:
                    result[f"arg_{i}"] = safe_serialize(arg)
            
            # Add keyword args
            for key, value in kwargs.items():
                result[key] = safe_serialize(value)
            
            return result
        except Exception:
            # Fallback: simple serialization
            return {
                "args": safe_serialize(args),
                "kwargs": safe_serialize(kwargs),
            }


# Overloaded signatures for type hints
@overload
def intercept(func: Callable[P, R]) -> Callable[P, R]:
    ...


@overload
def intercept(
    *,
    name: str | None = None,
    type: SpanType | str = SpanType.CUSTOM,
    capture_input: bool = True,
    capture_output: bool = True,
    capture_error: bool = True,
    metadata: dict[str, Any] | None = None,
    tags: list[str] | None = None,
    sample_rate: float | None = None,
) -> Callable[[Callable[P, R]], Callable[P, R]]:
    ...


def intercept(
    func: Callable[P, R] | None = None,
    *,
    name: str | None = None,
    type: SpanType | str = SpanType.CUSTOM,
    capture_input: bool = True,
    capture_output: bool = True,
    capture_error: bool = True,
    metadata: dict[str, Any] | None = None,
    tags: list[str] | None = None,
    sample_rate: float | None = None,
) -> Callable[P, R] | Callable[[Callable[P, R]], Callable[P, R]]:
    """Decorator to automatically trace function execution.
    
    Can be used with or without parentheses:
    
        @intercept
        def my_function():
            ...
    
        @intercept(name="custom-name", type="llm")
        def my_function():
            ...
    
    Args:
        func: Function to decorate (when used without parentheses)
        name: Custom span name (defaults to function name)
        type: Span type (llm, tool, retrieval, embedding, agent, chain, custom)
        capture_input: Whether to capture function arguments
        capture_output: Whether to capture return value
        capture_error: Whether to capture exceptions
        metadata: Static metadata to add to span
        tags: Tags to add to span
        sample_rate: Override the default sample rate
    
    Returns:
        Decorated function or decorator
    """
    decorator = InterceptDecorator(
        name=name,
        type=type,
        capture_input=capture_input,
        capture_output=capture_output,
        capture_error=capture_error,
        metadata=metadata,
        tags=tags,
        sample_rate=sample_rate,
    )

    if func is not None:
        # Used without parentheses: @intercept
        return decorator(func)
    else:
        # Used with parentheses: @intercept(...)
        return decorator

