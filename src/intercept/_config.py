"""Configuration management for the Intercept SDK."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml


@dataclass
class TransportConfig:
    """Transport layer configuration."""

    batch_size: int = 100
    flush_interval: float = 5.0
    max_queue_size: int = 10000
    timeout: float = 30.0
    max_connections: int = 10
    keepalive: float = 60.0
    compression: str = "gzip"
    max_retries: int = 5


@dataclass
class SamplingRule:
    """A sampling rule for specific spans."""

    match: dict[str, Any] = field(default_factory=dict)
    rate: float = 1.0


@dataclass
class SamplingConfig:
    """Sampling configuration."""

    rate: float = 1.0
    rules: list[SamplingRule] = field(default_factory=list)


@dataclass
class RedactionConfig:
    """Redaction configuration for sensitive data."""

    patterns: list[str] = field(default_factory=lambda: ["password", "api_key", "secret", "token"])


@dataclass
class IntegrationsConfig:
    """Framework integrations configuration."""

    openai: bool = True
    anthropic: bool = True
    langchain: bool = True
    llamaindex: bool = True
    crewai: bool = True
    autogen: bool = True


@dataclass
class InterceptConfig:
    """Main configuration for the Intercept SDK."""

    api_key: str | None = None
    project_id: str | None = None
    environment: str | None = None
    release: str | None = None
    base_url: str = "https://api.intercept.dev"
    debug: bool = False
    disabled: bool = False

    transport: TransportConfig = field(default_factory=TransportConfig)
    sampling: SamplingConfig = field(default_factory=SamplingConfig)
    redaction: RedactionConfig = field(default_factory=RedactionConfig)
    integrations: IntegrationsConfig = field(default_factory=IntegrationsConfig)

    # Computed properties
    sample_rate: float = 1.0
    batch_size: int = 100
    flush_interval: float = 5.0
    max_queue_size: int = 10000

    def __post_init__(self) -> None:
        """Sync shorthand properties with transport config."""
        self.sample_rate = self.sampling.rate
        self.batch_size = self.transport.batch_size
        self.flush_interval = self.transport.flush_interval
        self.max_queue_size = self.transport.max_queue_size


def _interpolate_env_vars(value: str) -> str:
    """Interpolate environment variables in string values."""
    if isinstance(value, str) and value.startswith("${") and value.endswith("}"):
        env_var = value[2:-1]
        return os.environ.get(env_var, "")
    return value


def _process_config_dict(data: dict[str, Any]) -> dict[str, Any]:
    """Process a config dictionary, interpolating env vars."""
    result: dict[str, Any] = {}
    for key, value in data.items():
        if isinstance(value, str):
            result[key] = _interpolate_env_vars(value)
        elif isinstance(value, dict):
            result[key] = _process_config_dict(value)
        elif isinstance(value, list):
            result[key] = [
                _interpolate_env_vars(v) if isinstance(v, str) else v
                for v in value
            ]
        else:
            result[key] = value
    return result


def load_config_file() -> dict[str, Any]:
    """Load configuration from file if it exists.
    
    Looks for .intercept.yaml or intercept.yaml in the current directory.
    """
    config_files = [".intercept.yaml", "intercept.yaml", ".intercept.yml", "intercept.yml"]
    
    for filename in config_files:
        path = Path(filename)
        if path.exists():
            try:
                with open(path) as f:
                    data = yaml.safe_load(f) or {}
                return _process_config_dict(data)
            except Exception:
                pass
    
    return {}


def load_from_env() -> dict[str, Any]:
    """Load configuration from environment variables."""
    config: dict[str, Any] = {}
    
    env_mapping = {
        "INTERCEPT_API_KEY": "api_key",
        "INTERCEPT_PROJECT_ID": "project_id",
        "INTERCEPT_ENVIRONMENT": "environment",
        "INTERCEPT_RELEASE": "release",
        "INTERCEPT_BASE_URL": "base_url",
        "INTERCEPT_SAMPLE_RATE": "sample_rate",
        "INTERCEPT_DEBUG": "debug",
        "INTERCEPT_DISABLED": "disabled",
    }
    
    for env_var, config_key in env_mapping.items():
        value = os.environ.get(env_var)
        if value is not None:
            # Type conversion
            if config_key in ("debug", "disabled"):
                config[config_key] = value.lower() in ("true", "1", "yes")
            elif config_key == "sample_rate":
                try:
                    config[config_key] = float(value)
                except ValueError:
                    pass
            else:
                config[config_key] = value
    
    return config


def create_config(**kwargs: Any) -> InterceptConfig:
    """Create configuration from multiple sources.
    
    Priority order (highest to lowest):
    1. Direct arguments
    2. Environment variables
    3. Config file
    4. Defaults
    """
    # Start with defaults
    config_dict: dict[str, Any] = {}
    
    # Load from file
    file_config = load_config_file()
    config_dict.update(file_config)
    
    # Load from environment
    env_config = load_from_env()
    config_dict.update(env_config)
    
    # Apply direct arguments (highest priority)
    for key, value in kwargs.items():
        if value is not None:
            config_dict[key] = value
    
    # Handle nested configs
    transport_dict = config_dict.pop("transport", {})
    sampling_dict = config_dict.pop("sampling", {})
    redaction_dict = config_dict.pop("redaction", {})
    integrations_dict = config_dict.pop("integrations", {})
    
    # Create nested config objects
    transport = TransportConfig(**transport_dict) if transport_dict else TransportConfig()
    
    # Handle sampling rules
    if sampling_dict and "rules" in sampling_dict:
        rules = [SamplingRule(**r) for r in sampling_dict.pop("rules", [])]
        sampling = SamplingConfig(rules=rules, **sampling_dict)
    elif sampling_dict:
        sampling = SamplingConfig(**sampling_dict)
    else:
        sampling = SamplingConfig()
    
    # Handle sample_rate shorthand
    if "sample_rate" in config_dict:
        sampling.rate = config_dict.pop("sample_rate")
    
    # Handle transport shortcuts
    for key in ["batch_size", "flush_interval", "max_queue_size"]:
        if key in config_dict:
            setattr(transport, key, config_dict.pop(key))
    
    redaction = RedactionConfig(**redaction_dict) if redaction_dict else RedactionConfig()
    integrations = IntegrationsConfig(**integrations_dict) if integrations_dict else IntegrationsConfig()
    
    return InterceptConfig(
        transport=transport,
        sampling=sampling,
        redaction=redaction,
        integrations=integrations,
        **config_dict,
    )

