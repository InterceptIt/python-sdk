#!/usr/bin/env python3
"""
Minimal test application for Intercept Python SDK
"""
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

import intercept
import time


@intercept.intercept
def simple_function(message: str) -> str:
    """Simple function to test basic tracing"""
    return f"Processed: {message}"


@intercept.intercept(type="llm", name="Mock LLM Call")
def mock_llm_call(prompt: str) -> dict:
    """Mock LLM call to test LLM-specific tracing"""
    time.sleep(0.1)  # Simulate processing
    return {
        "response": f"AI response to: {prompt}",
        "model": "gpt-4",
        "tokens": 25
    }


def test_context_managers():
    """Test trace and span context managers"""
    with intercept.trace("Test Workflow", user_id="test-user") as trace:
        print(f"Created trace: {trace.trace_id}")
        
        with intercept.span("Data Processing", type="tool") as span:
            span.set_input({"data": "test input"})
            result = {"processed": "test output"}
            span.set_output(result)
            print(f"Created span: {span.span_id}")


def main():
    """Main test function"""
    print("🚀 Testing Intercept Python SDK")
    
    # Initialize SDK with valid UUID-based API key
    # API key format: int_<project_id>_<secret>
    # The project_id MUST be a valid UUID for the server's ClickHouse database
    intercept.init(
        api_key="int_550e8400-e29b-41d4-a716-446655440099_sk_test123",
        base_url="http://localhost:8080/api/v1",
        debug=True
    )
    
    try:
        # Test decorator
        result1 = simple_function("Hello World")
        print(f"✅ Decorator test: {result1}")
        
        # Test LLM decorator
        result2 = mock_llm_call("What is AI?")
        print(f"✅ LLM decorator test: {result2}")
        
        # Test context managers
        test_context_managers()
        print("✅ Context manager test completed")
        
        # Force flush
        intercept.flush()
        print("✅ Data flushed to server")
        
    except Exception as e:
        print(f"❌ Test failed: {e}")
        import traceback
        traceback.print_exc()
    
    finally:
        intercept.shutdown()
        print("🧹 SDK shutdown")


if __name__ == "__main__":
    main()
