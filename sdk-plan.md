# Intercept Python SDK Plan
## Phase 1: Core Instrumentation & Framework Integrations

**Timeline:** Weeks 15-16 (aligned with server Phase 1)  
**Team:** 1-2 SDK Engineers  
**Package Name:** `intercept-ai`  
**Python Version:** 3.9+  
**Version:** 1.0

---

## Table of Contents

1. [Overview](#1-overview)
2. [Architecture](#2-architecture)
3. [Core API Design](#3-core-api-design)
4. [Decorator & Context Manager API](#4-decorator--context-manager-api)
5. [Framework Integrations](#5-framework-integrations)
6. [Transport Layer](#6-transport-layer)
7. [Configuration](#7-configuration)
8. [Error Handling](#8-error-handling)
9. [Testing Strategy](#9-testing-strategy)
10. [Package Structure](#10-package-structure)
11. [Release Plan](#11-release-plan)

---

## 1. Overview

### 1.1 Vision

The Intercept Python SDK provides zero-friction instrumentation for AI/ML applications, enabling developers to capture traces, spans, and events with minimal code changes. The SDK prioritizes developer experience while maintaining production-grade reliability.

### 1.2 Core Objectives

| Objective | Description |
|-----------|-------------|
| **Zero-Friction Setup** | `pip install intercept-ai` + 2 lines of config |
| **Automatic Instrumentation** | Framework-specific integrations that "just work" |
| **Type Safety** | Full type hints for IDE autocomplete and static analysis |
| **Async Native** | First-class support for asyncio, trio, and anyio |
| **Production Ready** | Batching, retries, sampling, and graceful degradation |
| **Minimal Overhead** | < 1ms latency impact per traced operation |

### 1.3 Design Principles

1. **Convention over Configuration** — Sensible defaults, override when needed
2. **Fail Silent** — SDK errors never crash user applications
3. **Lazy Initialization** — No overhead until first trace
4. **Thread/Async Safe** — Safe for concurrent use
5. **Context Propagation** — Automatic parent-child span linking

---

## 2. Architecture

### 2.1 High-Level Architecture

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                              User Application                                │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                              │
│   ┌─────────────────┐   ┌─────────────────┐   ┌─────────────────────────┐   │
│   │   @observe      │   │  with span():   │   │   Framework Callbacks   │   │
│   │   Decorator     │   │  Context Mgr    │   │   (LangChain, etc.)     │   │
│   └────────┬────────┘   └────────┬────────┘   └────────────┬────────────┘   │
│            │                     │                          │                │
│            └─────────────────────┴──────────────────────────┘                │
│                                  │                                           │
│                                  ▼                                           │
│   ┌─────────────────────────────────────────────────────────────────────┐   │
│   │                         Intercept Client                             │   │
│   │                                                                      │   │
│   │   ┌─────────────┐  ┌─────────────┐  ┌─────────────┐  ┌───────────┐  │   │
│   │   │   Tracer    │  │   Context   │  │   Sampler   │  │  Config   │  │   │
│   │   │             │  │   Manager   │  │             │  │  Manager  │  │   │
│   │   └─────────────┘  └─────────────┘  └─────────────┘  └───────────┘  │   │
│   └─────────────────────────────────────────────────────────────────────┘   │
│                                  │                                           │
│                                  ▼                                           │
│   ┌─────────────────────────────────────────────────────────────────────┐   │
│   │                        Transport Layer                               │   │
│   │                                                                      │   │
│   │   ┌─────────────┐  ┌─────────────┐  ┌─────────────┐  ┌───────────┐  │   │
│   │   │   Batcher   │  │   Retry     │  │   Offline   │  │   HTTP    │  │   │
│   │   │   (Queue)   │  │   Handler   │  │   Buffer    │  │   Client  │  │   │
│   │   └─────────────┘  └─────────────┘  └─────────────┘  └───────────┘  │   │
│   └─────────────────────────────────────────────────────────────────────┘   │
│                                  │                                           │
└──────────────────────────────────┼───────────────────────────────────────────┘
                                   │
                                   ▼
                        ┌─────────────────────┐
                        │  Intercept Server   │
                        │  POST /api/v1/...   │
                        └─────────────────────┘
```

### 2.2 Component Responsibilities

| Component | Responsibility |
|-----------|----------------|
| **Tracer** | Create and manage traces and spans |
| **Context Manager** | Thread-local and async context propagation |
| **Sampler** | Decide which traces to record (head-based sampling) |
| **Config Manager** | Load and validate configuration |
| **Batcher** | Batch spans for efficient network usage |
| **Retry Handler** | Exponential backoff on failures |
| **Offline Buffer** | Persist spans when server unreachable |
| **HTTP Client** | Async HTTP with connection pooling |

### 2.3 Data Flow

```
@observe decorator called
         │
         ▼
┌─────────────────────┐
│  Check if sampled   │──── No ────▶ Return original function result
└─────────────────────┘
         │ Yes
         ▼
┌─────────────────────┐
│  Get/Create trace   │
│  from context       │
└─────────────────────┘
         │
         ▼
┌─────────────────────┐
│  Create span with   │
│  parent reference   │
└─────────────────────┘
         │
         ▼
┌─────────────────────┐
│  Execute function   │
│  Capture input/out  │
└─────────────────────┘
         │
         ▼
┌─────────────────────┐
│  Complete span      │
│  Add to batch queue │
└─────────────────────┘
         │
         ▼
┌─────────────────────┐
│  Background worker  │
│  flushes to server  │
└─────────────────────┘
```

---

## 3. Core API Design

### 3.1 Client Initialization

```python
# Minimal setup
import intercept
intercept.init(api_key="int_...")

# Full configuration
intercept.init(
    api_key="int_...",
    project_id="proj_...",
    environment="production",
    release="v1.2.3",
    base_url="https://api.intercept.dev",
    sample_rate=1.0,
    batch_size=100,
    flush_interval=5.0,
    max_queue_size=10000,
    debug=False,
)
```

### 3.2 Trace API

```python
# Create trace explicitly
trace = intercept.trace(
    name="customer-support-query",
    user_id="user-123",
    session_id="sess-abc",
    metadata={"priority": "high"},
    tags=["production", "premium-user"],
)

# Use as context manager
with intercept.trace("my-trace") as trace:
    # All spans created here are part of this trace
    pass

# Access current trace
current_trace = intercept.get_current_trace()
```

### 3.3 Span API

```python
# Create span within trace context
with intercept.span("process-request") as span:
    span.set_input({"query": "..."})
    result = process(query)
    span.set_output({"response": result})

# With type annotation
with intercept.span("llm-call", type="llm") as span:
    span.set_model("gpt-4")
    span.set_tokens(prompt=100, completion=50)
    span.set_cost(0.0045)

# Nested spans
with intercept.span("parent") as parent:
    with intercept.span("child") as child:
        # child.parent_span_id == parent.span_id
        pass
```

### 3.4 Event API

```python
# Log event to current span
intercept.event(
    name="cache-miss",
    type="metric",
    level="info",
    message="Cache miss for key: user_123",
    attributes={"key": "user_123", "cache": "redis"},
)

# Log error event
intercept.event(
    name="validation-error",
    type="error",
    level="error",
    message="Invalid input format",
    attributes={"field": "email", "value": "invalid"},
)
```

### 3.5 Session API

```python
# Create or continue session
with intercept.session("sess-123", user_id="user-456") as session:
    # All traces in this block belong to the session
    with intercept.trace("turn-1"):
        pass
    with intercept.trace("turn-2"):
        pass

# Get session context
session_id = intercept.get_current_session_id()
```

---

## 4. Decorator & Context Manager API

### 4.1 @observe Decorator

```python
from intercept import observe

# Basic usage
@observe
def process_query(query: str) -> str:
    return llm.complete(query)

# With configuration
@observe(
    name="custom-name",
    type="llm",
    capture_input=True,
    capture_output=True,
    metadata={"version": "v2"},
)
def chat_completion(messages: list) -> str:
    return openai.chat.completions.create(messages=messages)

# Async support
@observe
async def async_process(query: str) -> str:
    return await llm.acomplete(query)

# Generator support
@observe
def stream_response(query: str):
    for chunk in llm.stream(query):
        yield chunk

# Class method support
class Agent:
    @observe
    def run(self, task: str) -> str:
        return self.execute(task)
```

### 4.2 @observe Configuration Options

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

### 4.3 Context Manager Variants

```python
# Standard context manager
with intercept.span("operation") as span:
    pass

# Async context manager
async with intercept.span("async-operation") as span:
    pass

# Start/end manually (not recommended)
span = intercept.start_span("manual")
try:
    # work
finally:
    span.end()
```

### 4.4 Input/Output Capture

```python
# Automatic capture
@observe(capture_input=True, capture_output=True)
def my_function(a, b, c=None):
    return {"result": a + b}
# Captured input: {"a": 1, "b": 2, "c": None}
# Captured output: {"result": 3}

# Custom serialization
@observe
def with_custom_serialization(data: CustomObject):
    with intercept.current_span() as span:
        span.set_input(data.to_dict())  # Custom serialization
        result = process(data)
        span.set_output(str(result))
    return result

# Sensitive data redaction
@observe(capture_input=False)  # Don't capture PII
def process_user_data(user_email: str, ssn: str):
    pass
```

---

## 5. Framework Integrations

### 5.1 OpenAI Integration

```python
from intercept.integrations.openai import patch_openai

# Automatic patching
patch_openai()

# Now all OpenAI calls are traced
response = openai.chat.completions.create(
    model="gpt-4",
    messages=[{"role": "user", "content": "Hello"}]
)
# Automatically creates span with:
# - type: "llm"
# - model: "gpt-4"
# - prompt_tokens, completion_tokens
# - cost calculation
# - full request/response
```

### 5.2 Anthropic Integration

```python
from intercept.integrations.anthropic import patch_anthropic

patch_anthropic()

response = anthropic.messages.create(
    model="claude-3-opus-20240229",
    messages=[{"role": "user", "content": "Hello"}]
)
# Traced automatically
```

### 5.3 LangChain Integration

```python
from intercept.integrations.langchain import InterceptCallbackHandler

# As callback handler
handler = InterceptCallbackHandler()
chain.invoke({"input": "..."}, callbacks=[handler])

# Or globally
from langchain.globals import set_llm_cache
set_llm_cache(InterceptCallbackHandler())

# Captures:
# - Chain execution
# - LLM calls
# - Tool usage
# - Retriever calls
# - Agent decisions
```

### 5.4 LlamaIndex Integration

```python
from intercept.integrations.llamaindex import InterceptSpanHandler

# Set as global handler
from llama_index.core import Settings
Settings.callback_manager.add_handler(InterceptSpanHandler())

# Captures:
# - Query pipeline
# - Retrieval
# - Synthesis
# - Node postprocessing
```

### 5.5 CrewAI Integration

```python
from intercept.integrations.crewai import patch_crewai

patch_crewai()

# All crew executions are traced
crew = Crew(agents=[...], tasks=[...])
result = crew.kickoff()
# Traces agent collaboration, task execution, tool usage
```

### 5.6 AutoGen Integration

```python
from intercept.integrations.autogen import patch_autogen

patch_autogen()

# Multi-agent conversations traced
assistant = AssistantAgent(...)
user = UserProxyAgent(...)
user.initiate_chat(assistant, message="...")
# Traces all agent interactions
```

### 5.7 Integration Matrix

| Framework | Auto-Patch | Callback | LLM Calls | Tools | Retrieval | Agents |
|-----------|------------|----------|-----------|-------|-----------|--------|
| OpenAI | ✓ | - | ✓ | ✓ | - | - |
| Anthropic | ✓ | - | ✓ | ✓ | - | - |
| LangChain | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| LlamaIndex | ✓ | ✓ | ✓ | ✓ | ✓ | - |
| CrewAI | ✓ | - | ✓ | ✓ | - | ✓ |
| AutoGen | ✓ | - | ✓ | ✓ | - | ✓ |
| Haystack | ✓ | ✓ | ✓ | ✓ | ✓ | - |

---

## 6. Transport Layer

### 6.1 Batching Strategy

```
┌─────────────────────────────────────────────────────────────────┐
│                        Batch Queue                               │
│                                                                  │
│   ┌─────────┐ ┌─────────┐ ┌─────────┐ ┌─────────┐              │
│   │ Span 1  │ │ Span 2  │ │ Span 3  │ │  ...    │              │
│   └─────────┘ └─────────┘ └─────────┘ └─────────┘              │
│                                                                  │
│   Flush when: batch_size >= 100 OR elapsed >= 5 seconds         │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
                    POST /api/v1/traces/batch
                    Content-Type: application/json
                    [{"trace": {...}, "spans": [...]}]
```

### 6.2 Retry Strategy

| Attempt | Delay | Max Retries |
|---------|-------|-------------|
| 1 | 1s | - |
| 2 | 2s | - |
| 3 | 4s | - |
| 4 | 8s | - |
| 5 | 16s | Stop |

Retry on: `429`, `500`, `502`, `503`, `504`, network errors

### 6.3 Offline Buffer

```python
# When server unreachable, spans are persisted locally
~/.intercept/
  └── buffer/
      ├── batch_001.json
      ├── batch_002.json
      └── ...

# On reconnection, buffered spans are sent
# Max buffer size: 10MB (configurable)
# Buffer TTL: 24 hours
```

### 6.4 HTTP Client Configuration

| Setting | Default | Description |
|---------|---------|-------------|
| `timeout` | 30s | Request timeout |
| `max_connections` | 10 | Connection pool size |
| `keepalive` | 60s | Connection keepalive |
| `compression` | gzip | Request compression |

---

## 7. Configuration

### 7.1 Configuration Sources (Priority Order)

1. **Direct arguments** to `intercept.init()`
2. **Environment variables** (`INTERCEPT_*`)
3. **Config file** (`.intercept.yaml`, `intercept.yaml`)
4. **Defaults**

### 7.2 Environment Variables

| Variable | Description |
|----------|-------------|
| `INTERCEPT_API_KEY` | API key for authentication |
| `INTERCEPT_PROJECT_ID` | Project identifier |
| `INTERCEPT_ENVIRONMENT` | Environment name |
| `INTERCEPT_RELEASE` | Release version |
| `INTERCEPT_BASE_URL` | Server URL |
| `INTERCEPT_SAMPLE_RATE` | Sampling rate (0.0-1.0) |
| `INTERCEPT_DEBUG` | Enable debug logging |
| `INTERCEPT_DISABLED` | Disable SDK entirely |

### 7.3 Config File

```yaml
# .intercept.yaml
api_key: ${INTERCEPT_API_KEY}  # Supports env var interpolation
project_id: proj_abc123
environment: production
release: v1.2.3

transport:
  batch_size: 100
  flush_interval: 5.0
  max_queue_size: 10000
  timeout: 30

sampling:
  rate: 1.0
  rules:
    - match: { name: "health-check" }
      rate: 0.0  # Don't trace health checks

integrations:
  openai: true
  anthropic: true
  langchain: true

redaction:
  patterns:
    - "password"
    - "api_key"
    - "ssn"
```

### 7.4 Runtime Configuration

```python
# Check if SDK is enabled
if intercept.is_enabled():
    pass

# Update sample rate at runtime
intercept.set_sample_rate(0.5)

# Force flush
intercept.flush()

# Shutdown gracefully
intercept.shutdown()
```

---

## 8. Error Handling

### 8.1 Error Philosophy

| Scenario | Behavior |
|----------|----------|
| SDK initialization fails | Log warning, continue without tracing |
| Network error | Retry with backoff, buffer offline |
| Invalid trace data | Log warning, skip trace |
| Server returns error | Retry if retryable, log if not |
| Exception in user code | Capture in span, re-raise exception |

### 8.2 Exception Capture

```python
@observe
def risky_operation():
    raise ValueError("Something went wrong")

# Span captures:
# - status: "error"
# - error.type: "ValueError"
# - error.message: "Something went wrong"
# - error.stacktrace: "..."
# Exception is re-raised to caller
```

### 8.3 Debug Mode

```python
intercept.init(debug=True)
# Enables:
# - Verbose logging to stderr
# - Stack traces for SDK errors
# - Request/response logging
# - Performance metrics
```

---

## 9. Testing Strategy

### 9.1 Test Categories

| Category | Coverage Target |
|----------|-----------------|
| Unit tests | 90% |
| Integration tests | 80% |
| E2E tests | Key flows |
| Performance tests | Latency, memory |

### 9.2 Testing Utilities

```python
from intercept.testing import mock_intercept, captured_spans

# Mock for unit tests
with mock_intercept() as mock:
    my_function()
    assert len(mock.spans) == 1
    assert mock.spans[0].name == "my_function"

# Capture spans without sending
with captured_spans() as spans:
    my_function()
    assert spans[0].metadata["key"] == "value"

# Disable in tests
intercept.init(disabled=True)
```

### 9.3 Test Matrix

| Python Version | OS | Test Type |
|----------------|-----|-----------|
| 3.9 | Ubuntu | Full |
| 3.10 | Ubuntu | Full |
| 3.11 | Ubuntu | Full |
| 3.12 | Ubuntu | Full |
| 3.11 | macOS | Core |
| 3.11 | Windows | Core |

---

## 10. Package Structure

```
intercept-python/
├── src/
│   └── intercept/
│       ├── __init__.py              # Public API exports
│       ├── _client.py               # InterceptClient class
│       ├── _tracer.py               # Tracer implementation
│       ├── _context.py              # Context propagation
│       ├── _sampler.py              # Sampling logic
│       ├── _config.py               # Configuration management
│       ├── _transport.py            # HTTP transport
│       ├── _batcher.py              # Batch queue
│       ├── _buffer.py               # Offline buffer
│       ├── _serializer.py           # JSON serialization
│       ├── _utils.py                # Utilities
│       │
│       ├── decorators/
│       │   ├── __init__.py
│       │   └── observe.py           # @observe decorator
│       │
│       ├── integrations/
│       │   ├── __init__.py
│       │   ├── openai.py
│       │   ├── anthropic.py
│       │   ├── langchain.py
│       │   ├── llamaindex.py
│       │   ├── crewai.py
│       │   └── autogen.py
│       │
│       ├── types/
│       │   ├── __init__.py
│       │   ├── trace.py
│       │   ├── span.py
│       │   ├── event.py
│       │   └── enums.py
│       │
│       └── testing/
│           ├── __init__.py
│           └── mocks.py
│
├── tests/
│   ├── unit/
│   ├── integration/
│   └── e2e/
│
├── examples/
│   ├── basic/
│   ├── langchain/
│   ├── llamaindex/
│   └── async/
│
├── pyproject.toml
├── README.md
├── CHANGELOG.md
└── LICENSE
```

### 10.1 Dependencies

```toml
[project]
dependencies = [
    "httpx>=0.25.0",        # Async HTTP client
    "pydantic>=2.0",        # Data validation
    "typing-extensions>=4.0", # Backport type hints
]

[project.optional-dependencies]
openai = ["openai>=1.0"]
anthropic = ["anthropic>=0.18"]
langchain = ["langchain>=0.1"]
llamaindex = ["llama-index>=0.10"]
all = ["intercept-ai[openai,anthropic,langchain,llamaindex]"]
```

---

## 11. Release Plan

### 11.1 Version Strategy

| Version | Description |
|---------|-------------|
| 0.1.0 | Alpha - Core tracing |
| 0.2.0 | Alpha - Framework integrations |
| 0.9.0 | Beta - Feature complete |
| 1.0.0 | Stable release |

### 11.2 Release Checklist

- [ ] All tests passing
- [ ] Documentation updated
- [ ] CHANGELOG updated
- [ ] Version bumped
- [ ] PyPI publish
- [ ] GitHub release
- [ ] Docs site updated

### 11.3 Week 15-16 Deliverables

| Week | Deliverables |
|------|--------------|
| 15 | Core SDK, @observe, OpenAI/Anthropic |
| 16 | LangChain, LlamaIndex, PyPI publish |

### 11.4 Success Criteria

- [ ] `pip install intercept-ai` works
- [ ] @observe decorator traces functions
- [ ] OpenAI calls auto-instrumented
- [ ] LangChain chains fully traced
- [ ] < 5 minute integration time
- [ ] < 1ms overhead per span

---

## Appendix

### A. API Reference Summary

```python
# Initialization
intercept.init(api_key, **options)
intercept.shutdown()
intercept.flush()

# Tracing
intercept.trace(name, **options)
intercept.span(name, **options)
intercept.event(name, **options)

# Context
intercept.get_current_trace()
intercept.get_current_span()
intercept.get_current_session_id()

# Decorators
@intercept.observe(**options)

# Utilities
intercept.is_enabled()
intercept.set_sample_rate(rate)
```

### B. Span Types

| Type | Use Case |
|------|----------|
| `llm` | LLM API calls |
| `tool` | Tool/function execution |
| `retrieval` | Vector DB queries |
| `embedding` | Embedding generation |
| `agent` | Agent orchestration |
| `chain` | Chain/pipeline execution |
| `custom` | User-defined operations |

---

*Document Version: 1.0*  
*Last Updated: December 2024*  
*Related: [Server Plan](../server/server-plan.md)*


