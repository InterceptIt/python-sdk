# Intercept Python SDK

Zero-friction instrumentation for AI/ML applications. Capture traces, spans, and events with minimal code changes.

## Installation

```bash
pip install intercept-ai
```

## Quick Start

```python
from intercept import init, intercept

# Initialize the SDK
init(api_key="int_...")

# Use the @intercept decorator to trace functions
@intercept
def process_query(query: str) -> str:
    return llm.complete(query)

# Or use context managers for more control
from intercept import trace, span

with trace("my-workflow"):
    with span("process-data") as s:
        s.set_input({"query": "..."})
        result = process(query)
        s.set_output(result)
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

# Basic usage - just add @intercept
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

# Class methods
class MyAgent:
    @intercept
    def run(self, task: str) -> str:
        return self.execute(task)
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
from intercept import trace

with trace("customer-support-query", user_id="user-123") as t:
    # All spans created here belong to this trace
    pass
```

### Spans

```python
from intercept import span

with span("llm-call", type="llm") as s:
    s.set_input({"prompt": "Hello"})
    s.set_model("gpt-4")
    s.set_tokens(prompt=100, completion=50)
    s.set_output({"response": "Hi there!"})
```

### Sessions

```python
from intercept import session, trace

with session(user_id="user-123") as session_id:
    # Multiple traces in the same session
    with trace("turn-1"):
        handle_message(msg1)
    with trace("turn-2"):
        handle_message(msg2)
```

## Events

Log events within spans:

```python
from intercept import event

event(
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
from intercept import init

init(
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
from intercept import init, shutdown, flush, is_enabled, set_sample_rate

init(api_key, **options)      # Initialize SDK
shutdown()                     # Graceful shutdown
flush()                        # Force flush pending data
is_enabled()                   # Check if SDK is enabled
set_sample_rate(rate)          # Update sample rate
```

### Tracing

```python
from intercept import trace, span, event, session

with trace(name, **options):    # Create trace context
    pass

with span(name, **options):     # Create span context
    pass

event(name, **options)          # Log event

with session(session_id, **options):  # Create session context
    pass
```

### Decorator

```python
from intercept import intercept

@intercept                      # Basic usage
@intercept(name="...", type="llm")  # With options
```

### Context

```python
from intercept import get_current_trace, get_current_span, get_current_session_id

get_current_trace()        # Get current trace
get_current_span()         # Get current span
get_current_session_id()   # Get current session ID
```

## Related repositories

| Repo | Role |
|------|------|
| [server](https://github.com/InterceptIt/server) | Backend API |
| [dashboard](https://github.com/InterceptIt/dashboard) | Web UI |
| [ts-sdk](https://github.com/InterceptIt/ts-sdk) | TypeScript / JavaScript SDK |
| [go-sdk](https://github.com/InterceptIt/go-sdk) | Go SDK |

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md).

## License

[Apache License 2.0](LICENSE)

