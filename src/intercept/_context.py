"""Context propagation for the Intercept SDK.

Manages thread-local and async context for traces and spans.
"""

from __future__ import annotations

import contextvars
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from .types import Span, Trace


@dataclass
class InterceptContext:
    """Container for current tracing context."""

    trace: Trace | None = None
    span: Span | None = None
    session_id: str | None = None
    user_id: str | None = None


# Context variable for async-safe context propagation
_context_var: contextvars.ContextVar[InterceptContext] = contextvars.ContextVar(
    "intercept_context",
    default=InterceptContext(),
)


def get_context() -> InterceptContext:
    """Get the current context."""
    return _context_var.get()


def set_context(ctx: InterceptContext) -> contextvars.Token[InterceptContext]:
    """Set the current context, returning a token for restoration."""
    return _context_var.set(ctx)


def reset_context(token: contextvars.Token[InterceptContext]) -> None:
    """Reset context to a previous state using a token."""
    _context_var.reset(token)


def get_current_trace() -> Trace | None:
    """Get the current active trace."""
    return get_context().trace


def set_current_trace(trace: Trace | None) -> None:
    """Set the current active trace."""
    ctx = get_context()
    new_ctx = InterceptContext(
        trace=trace,
        span=ctx.span,
        session_id=ctx.session_id,
        user_id=ctx.user_id,
    )
    _context_var.set(new_ctx)


def get_current_span() -> Span | None:
    """Get the current active span."""
    return get_context().span


def set_current_span(span: Span | None) -> None:
    """Set the current active span."""
    ctx = get_context()
    new_ctx = InterceptContext(
        trace=ctx.trace,
        span=span,
        session_id=ctx.session_id,
        user_id=ctx.user_id,
    )
    _context_var.set(new_ctx)


def get_current_session_id() -> str | None:
    """Get the current session ID."""
    return get_context().session_id


def set_current_session_id(session_id: str | None) -> None:
    """Set the current session ID."""
    ctx = get_context()
    new_ctx = InterceptContext(
        trace=ctx.trace,
        span=ctx.span,
        session_id=session_id,
        user_id=ctx.user_id,
    )
    _context_var.set(new_ctx)


def get_current_user_id() -> str | None:
    """Get the current user ID."""
    return get_context().user_id


def set_current_user_id(user_id: str | None) -> None:
    """Set the current user ID."""
    ctx = get_context()
    new_ctx = InterceptContext(
        trace=ctx.trace,
        span=ctx.span,
        session_id=ctx.session_id,
        user_id=user_id,
    )
    _context_var.set(new_ctx)


class ContextScope:
    """Context manager for scoped context changes."""

    def __init__(
        self,
        trace: Trace | None = None,
        span: Span | None = None,
        session_id: str | None = None,
        user_id: str | None = None,
    ) -> None:
        self._new_trace = trace
        self._new_span = span
        self._new_session_id = session_id
        self._new_user_id = user_id
        self._token: contextvars.Token[InterceptContext] | None = None
        self._previous_ctx: InterceptContext | None = None

    def __enter__(self) -> "ContextScope":
        self._previous_ctx = get_context()
        new_ctx = InterceptContext(
            trace=self._new_trace if self._new_trace is not None else self._previous_ctx.trace,
            span=self._new_span if self._new_span is not None else self._previous_ctx.span,
            session_id=self._new_session_id if self._new_session_id is not None else self._previous_ctx.session_id,
            user_id=self._new_user_id if self._new_user_id is not None else self._previous_ctx.user_id,
        )
        self._token = set_context(new_ctx)
        return self

    def __exit__(self, exc_type: Any, exc_val: Any, exc_tb: Any) -> None:
        if self._token is not None:
            reset_context(self._token)

    async def __aenter__(self) -> "ContextScope":
        return self.__enter__()

    async def __aexit__(self, exc_type: Any, exc_val: Any, exc_tb: Any) -> None:
        self.__exit__(exc_type, exc_val, exc_tb)

