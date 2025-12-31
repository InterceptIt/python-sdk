"""Sampling logic for the Intercept SDK."""

from __future__ import annotations

import random
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from ._config import InterceptConfig, SamplingRule


class Sampler:
    """Determines whether traces/spans should be sampled."""

    def __init__(self, config: "InterceptConfig") -> None:
        """Initialize the sampler with configuration.
        
        Args:
            config: SDK configuration containing sampling settings
        """
        self._config = config
        self._default_rate = config.sampling.rate
        self._rules = config.sampling.rules

    def should_sample(
        self,
        name: str | None = None,
        span_type: str | None = None,
        metadata: dict[str, Any] | None = None,
        override_rate: float | None = None,
    ) -> bool:
        """Determine if a span should be sampled.
        
        Args:
            name: Span name for rule matching
            span_type: Span type for rule matching
            metadata: Span metadata for rule matching
            override_rate: Override the default sample rate
        
        Returns:
            True if the span should be sampled, False otherwise
        """
        # Check for disabled SDK
        if self._config.disabled:
            return False

        # Use override rate if provided
        if override_rate is not None:
            return self._sample_with_rate(override_rate)

        # Check rules in order
        for rule in self._rules:
            if self._matches_rule(rule, name, span_type, metadata):
                return self._sample_with_rate(rule.rate)

        # Fall back to default rate
        return self._sample_with_rate(self._default_rate)

    def _matches_rule(
        self,
        rule: "SamplingRule",
        name: str | None,
        span_type: str | None,
        metadata: dict[str, Any] | None,
    ) -> bool:
        """Check if a span matches a sampling rule.
        
        Args:
            rule: Sampling rule to check
            name: Span name
            span_type: Span type
            metadata: Span metadata
        
        Returns:
            True if the span matches the rule
        """
        match = rule.match
        
        if not match:
            return False

        if "name" in match:
            if name is None or match["name"] != name:
                return False

        if "type" in match:
            if span_type is None or match["type"] != span_type:
                return False

        if "metadata" in match and metadata:
            for key, value in match["metadata"].items():
                if metadata.get(key) != value:
                    return False

        return True

    def _sample_with_rate(self, rate: float) -> bool:
        """Make a sampling decision based on rate.
        
        Args:
            rate: Sampling rate between 0.0 and 1.0
        
        Returns:
            True if sampled, False otherwise
        """
        if rate <= 0.0:
            return False
        if rate >= 1.0:
            return True
        return random.random() < rate

    def update_rate(self, rate: float) -> None:
        """Update the default sampling rate.
        
        Args:
            rate: New sampling rate between 0.0 and 1.0
        """
        self._default_rate = max(0.0, min(1.0, rate))
        self._config.sampling.rate = self._default_rate

