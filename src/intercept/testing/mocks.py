"""Mock utilities for testing with the Intercept SDK."""

from __future__ import annotations

from contextlib import contextmanager
from typing import Any, Generator

from .._client import InterceptClient
from .._config import create_config
from .._sampler import Sampler
from .._tracer import Tracer
from ..types import Span, Trace


class MockTransport:
    """Mock transport that captures data instead of sending it."""

    def __init__(self) -> None:
        self.sent_data: list[Any] = []
        self._started = True  # Always "started" for mocks

    def start(self) -> None:
        self._started = True

    def stop(self, timeout: float = 5.0) -> None:
        self._started = False

    def send(self, data: Any) -> None:
        self.sent_data.append(data)

    def flush(self) -> None:
        pass

    def clear(self) -> None:
        self.sent_data.clear()


class MockInterceptClient:
    """Mock Intercept client for testing."""

    def __init__(self) -> None:
        self.spans: list[Span] = []
        self.traces: list[Trace] = []
        self._mock_transport = MockTransport()

    @property
    def sent_data(self) -> list[Any]:
        """Get all data that would have been sent."""
        return self._mock_transport.sent_data

    def clear(self) -> None:
        """Clear all captured data."""
        self.spans.clear()
        self.traces.clear()
        self._mock_transport.clear()


class CapturedSpans:
    """Container for captured spans during testing."""

    def __init__(self) -> None:
        self._spans: list[dict[str, Any]] = []

    def add(self, span_data: dict[str, Any]) -> None:
        """Add a captured span."""
        self._spans.append(span_data)

    def __iter__(self):
        return iter(self._spans)

    def __len__(self) -> int:
        return len(self._spans)

    def __getitem__(self, index: int) -> dict[str, Any]:
        return self._spans[index]

    def clear(self) -> None:
        """Clear captured spans."""
        self._spans.clear()

    @property
    def names(self) -> list[str]:
        """Get all span names."""
        return [s.get("name", "") for s in self._spans]

    def find_by_name(self, name: str) -> list[dict[str, Any]]:
        """Find spans by name."""
        return [s for s in self._spans if s.get("name") == name]

    def find_by_type(self, span_type: str) -> list[dict[str, Any]]:
        """Find spans by type."""
        return [s for s in self._spans if s.get("type") == span_type]


class CapturingTransport:
    """Transport that captures spans for testing."""

    def __init__(self, captured: CapturedSpans) -> None:
        self._captured = captured
        self._started = True

    def start(self) -> None:
        self._started = True

    def stop(self, timeout: float = 5.0) -> None:
        self._started = False

    def send(self, data: Any) -> None:
        if isinstance(data, dict):
            self._captured.add(data)

    def flush(self) -> None:
        pass


@contextmanager
def mock_intercept() -> Generator[MockInterceptClient, None, None]:
    """Context manager that mocks the Intercept client for testing.
    
    Usage:
        with mock_intercept() as mock:
            my_function()
            assert len(mock.sent_data) == 1
    
    Yields:
        MockInterceptClient with captured data
    """
    # Store original instance
    original_instance = InterceptClient._instance
    
    # Create mock client
    mock = MockInterceptClient()
    
    # Create a real client but with a mock transport
    config = create_config(disabled=False, api_key="test_key")
    client = InterceptClient(config)
    client._transport = mock._mock_transport
    client._initialized = True
    
    # Re-create tracer with the mock transport
    client._tracer = Tracer(config, client._sampler, client._transport)
    
    # Set as singleton
    InterceptClient._instance = client
    
    try:
        yield mock
    finally:
        # Restore original instance
        InterceptClient._instance = original_instance


@contextmanager
def captured_spans() -> Generator[CapturedSpans, None, None]:
    """Context manager that captures spans without sending them.
    
    Usage:
        with captured_spans() as spans:
            my_traced_function()
            assert len(spans) == 1
            assert spans[0]["name"] == "my_traced_function"
    
    Yields:
        CapturedSpans container with captured span data
    """
    captured = CapturedSpans()
    
    # Store original instance
    original_instance = InterceptClient._instance
    
    # Create capturing transport
    transport = CapturingTransport(captured)
    
    # Create client with capturing transport
    config = create_config(disabled=False, api_key="test_key")
    client = InterceptClient(config)
    client._transport = transport
    client._initialized = True
    
    # Re-create tracer with the capturing transport
    client._tracer = Tracer(config, client._sampler, client._transport)
    
    # Set as singleton
    InterceptClient._instance = client
    
    try:
        yield captured
    finally:
        # Restore original instance
        InterceptClient._instance = original_instance


def disable_intercept() -> None:
    """Disable Intercept globally (useful for tests).
    
    Usage:
        import intercept
        from intercept.testing import disable_intercept
        
        disable_intercept()
        # Now all tracing is disabled
    """
    if InterceptClient._instance is not None:
        InterceptClient._instance._config.disabled = True


def enable_intercept() -> None:
    """Re-enable Intercept globally.
    
    Usage:
        from intercept.testing import enable_intercept
        
        enable_intercept()
        # Tracing is re-enabled
    """
    if InterceptClient._instance is not None:
        InterceptClient._instance._config.disabled = False
