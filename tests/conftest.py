"""Pytest configuration for Intercept SDK tests."""

import pytest
import intercept
from intercept._client import InterceptClient


@pytest.fixture(autouse=True)
def reset_client():
    """Reset the Intercept client before each test."""
    # Store original
    original = InterceptClient._instance
    
    yield
    
    # Shutdown if a client was created during test
    if InterceptClient._instance is not None and InterceptClient._instance != original:
        try:
            InterceptClient._instance.shutdown()
        except Exception:
            pass
    
    # Restore original (usually None)
    InterceptClient._instance = original


@pytest.fixture
def initialized_client():
    """Provide an initialized but disabled client."""
    client = intercept.init(api_key="test_key", disabled=True)
    yield client
    intercept.shutdown()

