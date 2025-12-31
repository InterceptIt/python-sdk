# Intercept Python SDK

Zero-friction instrumentation for AI/ML applications. Capture traces, spans, and events with minimal code changes.

## Installation

```bash
pip install intercept-ai
```

## Quick Start

```python
import intercept

# Initialize the SDK
intercept.init(api_key="int_...")

# Use the @intercept decorator to trace functions
@intercept.intercept
def process_query(query: str) -> str:
    return llm.complete(query)

# Or use context managers for more control
with intercept.trace("my-workflow") as trace:
    with intercept.span("process-data") as span:
        span.set_input({"query": "..."})
        result = process(query)
        span.set_output(result)
```

## Features

- **Zero-Friction Setup** - Just `pip install` and 2 lines of config
- **Automatic Instrumentation** - Framework integrations that "just work"
- **Type Safety** - Full type hints for IDE autocomplete
- **Async Native** - First-class support for asyncio
- **Production Ready** - Batching, retries, and graceful degradation

## Decorator Usage

The `@intercept` decorator automatically traces function execution:

```python
from intercept import intercept

# Basic usage
@intercept
def my_function():
    return "result"

# With configuration
@intercept(
    name="custom-name",
    type="llm",
    capture_input=True,
    capture_output=True,
)
def chat_completion(messages: list) -> str:
    return openai.chat.completions.create(messages=messages)

# Async support
@intercept
async def async_process(query: str) -> str:
    return await llm.acomplete(query)
```

### Decorator Options

| Option | Type | Default | Description |
|--------|------|---------|-------------|
| `name` | str | function name | Span name |
| `type` | str | "custom" | Span type (llm, tool, retrieval, etc.) |
| `capture_input` | bool | True | Log function arguments |
| `capture_output` | bool | True | Log return value |
| `capture_error` | bool | True | Log exceptions |
| `metadata` | dict | {} | Static metadata |
| `tags` | list | [] | Span tags |
| `sample_rate` | float | None | Override global sample rate |

## Span Types

| Type | Use Case |
|------|----------|
| `llm` | LLM API calls |
| `tool` | Tool/function execution |
| `retrieval` | Vector DB queries |
| `embedding` | Embedding generation |
| `agent` | Agent orchestration |
| `chain` | Chain/pipeline execution |
| `custom` | User-defined operations |

## Context Managers

### Traces

```python
with intercept.trace("customer-support-query", user_id="user-123") as trace:
    # All spans created here belong to this trace
    pass
```

### Spans

```python
with intercept.span("llm-call", type="llm") as span:
    span.set_input({"prompt": "Hello"})
    span.set_model("gpt-4")
    span.set_tokens(prompt=100, completion=50)
    span.set_output({"response": "Hi there!"})
```

### Sessions

```python
with intercept.session(user_id="user-123") as session_id:
    # Multiple traces in the same session
    with intercept.trace("turn-1"):
        handle_message(msg1)
    with intercept.trace("turn-2"):
        handle_message(msg2)
```

## Events

Log events within spans:

```python
intercept.event(
    name="cache-miss",
    type="metric",
    level="info",
    message="Cache miss for key: user_123",
    attributes={"key": "user_123"},
)
```

## Framework Integrations

### OpenAI

```python
from intercept.integrations.openai import patch_openai

# Patch OpenAI for automatic tracing
patch_openai()

# All OpenAI calls are now traced automatically
response = openai.chat.completions.create(
    model="gpt-4",
    messages=[{"role": "user", "content": "Hello"}]
)
```

### Anthropic

```python
from intercept.integrations.anthropic import patch_anthropic

patch_anthropic()

response = anthropic.messages.create(
    model="claude-3-opus-20240229",
    messages=[{"role": "user", "content": "Hello"}]
)
```

## Configuration

### Environment Variables

| Variable | Description |
|----------|-------------|
| `INTERCEPT_API_KEY` | API key for authentication |
| `INTERCEPT_PROJECT_ID` | Project identifier |
| `INTERCEPT_ENVIRONMENT` | Environment name |
| `INTERCEPT_SAMPLE_RATE` | Sampling rate (0.0-1.0) |
| `INTERCEPT_DEBUG` | Enable debug logging |
| `INTERCEPT_DISABLED` | Disable SDK entirely |

### Programmatic Configuration

```python
intercept.init(
    api_key="int_...",
    project_id="proj_...",
    environment="production",
    release="v1.2.3",
    sample_rate=1.0,
    batch_size=100,
    flush_interval=5.0,
    debug=False,
)
```

## Testing

The SDK provides testing utilities:

```python
from intercept.testing import mock_intercept, captured_spans

# Mock the SDK for testing
with mock_intercept() as mock:
    my_function()
    assert len(mock.sent_data) == 1

# Capture spans without sending
with captured_spans() as spans:
    my_function()
    assert spans[0]["name"] == "my_function"
```

## API Reference

### Initialization

```python
intercept.init(api_key, **options)  # Initialize SDK
intercept.shutdown()                 # Graceful shutdown
intercept.flush()                    # Force flush pending data
intercept.is_enabled()               # Check if SDK is enabled
intercept.set_sample_rate(rate)      # Update sample rate
```

### Tracing

```python
intercept.trace(name, **options)     # Create trace context
intercept.span(name, **options)      # Create span context
intercept.event(name, **options)     # Log event
intercept.session(session_id, **options)  # Create session context
```

### Context

```python
intercept.get_current_trace()        # Get current trace
intercept.get_current_span()         # Get current span
intercept.current_span()             # Alias for get_current_span
intercept.get_current_session_id()   # Get current session ID
```

## License

MIT

