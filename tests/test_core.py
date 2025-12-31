"""Core SDK tests."""

import pytest
import intercept
from intercept.testing import mock_intercept, captured_spans
from intercept.types import SpanType, SpanStatus


class TestInitialization:
    """Tests for SDK initialization."""

    def test_init_creates_client(self):
        """Test that init creates a client instance."""
        client = intercept.init(api_key="test_key", disabled=True)
        assert client is not None
        intercept.shutdown()

    def test_init_with_env_config(self, monkeypatch):
        """Test initialization from environment variables."""
        monkeypatch.setenv("INTERCEPT_API_KEY", "env_key")
        monkeypatch.setenv("INTERCEPT_PROJECT_ID", "env_project")
        
        client = intercept.init(disabled=True)
        assert client.config.api_key == "env_key"
        assert client.config.project_id == "env_project"
        intercept.shutdown()

    def test_is_enabled_when_disabled(self):
        """Test is_enabled returns False when disabled."""
        intercept.init(disabled=True)
        assert not intercept.is_enabled()
        intercept.shutdown()


class TestDecorator:
    """Tests for the @intercept decorator."""

    def test_basic_decorator(self):
        """Test basic decorator functionality."""
        with captured_spans() as spans:
            @intercept.intercept
            def my_function():
                return "result"
            
            result = my_function()
            
            assert result == "result"
            assert len(spans) == 1
            assert "my_function" in spans[0]["name"]
            assert spans[0]["status"] == "success"

    def test_decorator_with_args(self):
        """Test decorator captures function arguments."""
        with captured_spans() as spans:
            @intercept.intercept(capture_input=True)
            def add(a, b):
                return a + b
            
            result = add(1, 2)
            
            assert result == 3
            assert len(spans) == 1
            assert spans[0]["input"]["a"] == 1
            assert spans[0]["input"]["b"] == 2

    def test_decorator_with_custom_name(self):
        """Test decorator with custom span name."""
        with captured_spans() as spans:
            @intercept.intercept(name="custom-operation")
            def my_function():
                return "result"
            
            my_function()
            
            assert spans[0]["name"] == "custom-operation"

    def test_decorator_captures_output(self):
        """Test decorator captures return value."""
        with captured_spans() as spans:
            @intercept.intercept(capture_output=True)
            def get_data():
                return {"key": "value"}
            
            get_data()
            
            assert spans[0]["output"] == {"key": "value"}

    def test_decorator_captures_exception(self):
        """Test decorator captures exceptions."""
        with captured_spans() as spans:
            @intercept.intercept
            def failing_function():
                raise ValueError("test error")
            
            with pytest.raises(ValueError):
                failing_function()
            
            assert len(spans) == 1
            assert spans[0]["status"] == "error"
            assert spans[0]["error"]["type"] == "ValueError"
            assert spans[0]["error"]["message"] == "test error"

    def test_decorator_with_llm_type(self):
        """Test decorator with LLM span type."""
        with captured_spans() as spans:
            @intercept.intercept(type="llm")
            def call_llm():
                return "response"
            
            call_llm()
            
            assert spans[0]["type"] == "llm"


class TestAsyncDecorator:
    """Tests for async decorator functionality."""

    @pytest.mark.asyncio
    async def test_async_decorator(self):
        """Test decorator with async function."""
        with captured_spans() as spans:
            @intercept.intercept
            async def async_function():
                return "async result"
            
            result = await async_function()
            
            assert result == "async result"
            assert len(spans) == 1
            assert "async_function" in spans[0]["name"]

    @pytest.mark.asyncio
    async def test_async_decorator_with_exception(self):
        """Test async decorator captures exceptions."""
        with captured_spans() as spans:
            @intercept.intercept
            async def async_failing():
                raise RuntimeError("async error")
            
            with pytest.raises(RuntimeError):
                await async_failing()
            
            assert spans[0]["status"] == "error"


class TestSpanContext:
    """Tests for span context managers."""

    def test_span_context_manager(self):
        """Test span context manager."""
        with captured_spans() as spans:
            with intercept.span("test-span") as span:
                span.set_input({"query": "test"})
                span.set_output({"result": "success"})
            
            assert len(spans) == 1
            assert spans[0]["name"] == "test-span"
            assert spans[0]["input"] == {"query": "test"}
            assert spans[0]["output"] == {"result": "success"}

    def test_nested_spans(self):
        """Test nested spans maintain parent-child relationship."""
        with captured_spans() as spans:
            with intercept.span("parent") as parent:
                with intercept.span("child") as child:
                    pass
            
            assert len(spans) == 2
            # Child span should reference parent
            parent_span = next(s for s in spans if s["name"] == "parent")
            child_span = next(s for s in spans if s["name"] == "child")
            assert child_span["parent_span_id"] == parent_span["span_id"]

    def test_span_with_llm_data(self):
        """Test span with LLM-specific data."""
        with captured_spans() as spans:
            with intercept.span("llm-call", type="llm") as span:
                span.set_model("gpt-4")
                span.set_tokens(prompt=100, completion=50)
                span.set_cost(0.0045)
            
            assert spans[0]["model"] == "gpt-4"
            assert spans[0]["prompt_tokens"] == 100
            assert spans[0]["completion_tokens"] == 50
            assert spans[0]["total_tokens"] == 150
            assert spans[0]["cost"] == 0.0045


class TestTraceContext:
    """Tests for trace context managers."""

    def test_trace_context_manager(self):
        """Test trace context manager."""
        with mock_intercept() as mock:
            with intercept.trace("test-trace", user_id="user-123") as trace:
                assert trace.name == "test-trace"
                assert trace.user_id == "user-123"


class TestEvents:
    """Tests for event logging."""

    def test_event_creation(self):
        """Test creating events."""
        with captured_spans() as spans:
            with intercept.span("test-span") as span:
                intercept.event(
                    name="test-event",
                    type="log",
                    level="info",
                    message="Test message",
                    attributes={"key": "value"},
                )
            
            # Events are attached to spans
            assert len(spans) == 1
            assert len(spans[0]["events"]) == 1
            assert spans[0]["events"][0]["name"] == "test-event"


class TestSampling:
    """Tests for sampling functionality."""

    def test_sample_rate_zero_skips_trace(self):
        """Test that sample rate 0 skips tracing."""
        with mock_intercept() as mock:
            @intercept.intercept(sample_rate=0.0)
            def never_traced():
                return "result"
            
            result = never_traced()
            assert result == "result"
            # No spans should be sent with 0 sample rate
            assert len(mock.sent_data) == 0

    def test_sample_rate_one_always_traces(self):
        """Test that sample rate 1 always traces."""
        with captured_spans() as spans:
            @intercept.intercept(sample_rate=1.0)
            def always_traced():
                return "result"
            
            always_traced()
            assert len(spans) == 1


class TestMockUtilities:
    """Tests for testing utilities."""

    def test_mock_intercept(self):
        """Test mock_intercept captures data."""
        with mock_intercept() as mock:
            @intercept.intercept
            def test_func():
                return 42
            
            test_func()
            
            assert len(mock.sent_data) == 1

    def test_captured_spans(self):
        """Test captured_spans utility."""
        with captured_spans() as spans:
            @intercept.intercept
            def my_func():
                return "test"
            
            my_func()
            
            assert len(spans) == 1
            assert any("my_func" in name for name in spans.names)


class TestUtils:
    """Tests for utility functions."""

    def test_generate_ids(self):
        """Test ID generation functions."""
        from intercept._utils import (
            generate_trace_id,
            generate_span_id,
            generate_event_id,
        )
        
        trace_id = generate_trace_id()
        assert trace_id.startswith("trace_")
        assert len(trace_id) == 22  # prefix + 16 chars
        
        span_id = generate_span_id()
        assert span_id.startswith("span_")
        
        event_id = generate_event_id()
        assert event_id.startswith("evt_")

    def test_safe_serialize(self):
        """Test safe serialization of various types."""
        from intercept._utils import safe_serialize
        
        # Basic types
        assert safe_serialize(None) is None
        assert safe_serialize(42) == 42
        assert safe_serialize("hello") == "hello"
        assert safe_serialize([1, 2, 3]) == [1, 2, 3]
        assert safe_serialize({"a": 1}) == {"a": 1}
        
        # Nested structures
        data = {"list": [1, {"nested": True}]}
        assert safe_serialize(data) == {"list": [1, {"nested": True}]}


class TestConfig:
    """Tests for configuration."""

    def test_default_config(self):
        """Test default configuration values."""
        from intercept._config import create_config
        
        config = create_config()
        assert config.sample_rate == 1.0
        assert config.batch_size == 100
        assert config.flush_interval == 5.0
        assert not config.debug
        assert not config.disabled

    def test_config_override(self):
        """Test configuration override."""
        from intercept._config import create_config
        
        config = create_config(
            api_key="test_key",
            sample_rate=0.5,
            debug=True,
        )
        assert config.api_key == "test_key"
        assert config.sample_rate == 0.5
        assert config.debug
