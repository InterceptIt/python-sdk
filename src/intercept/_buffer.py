"""Offline buffer for persisting spans when server is unreachable."""

from __future__ import annotations

import json
import logging
import os
import time
from pathlib import Path
from typing import Any

logger = logging.getLogger("intercept")

DEFAULT_BUFFER_DIR = Path.home() / ".intercept" / "buffer"
MAX_BUFFER_SIZE_BYTES = 10 * 1024 * 1024  # 10MB
BUFFER_TTL_SECONDS = 24 * 60 * 60  # 24 hours


class OfflineBuffer:
    """Persists spans to disk when the server is unreachable."""

    def __init__(
        self,
        buffer_dir: Path | str | None = None,
        max_size_bytes: int = MAX_BUFFER_SIZE_BYTES,
        ttl_seconds: int = BUFFER_TTL_SECONDS,
    ) -> None:
        """Initialize the offline buffer.
        
        Args:
            buffer_dir: Directory to store buffered data
            max_size_bytes: Maximum total buffer size in bytes
            ttl_seconds: Time-to-live for buffered items
        """
        self._buffer_dir = Path(buffer_dir) if buffer_dir else DEFAULT_BUFFER_DIR
        self._max_size_bytes = max_size_bytes
        self._ttl_seconds = ttl_seconds
        self._initialized = False

    def _ensure_initialized(self) -> None:
        """Ensure buffer directory exists."""
        if not self._initialized:
            try:
                self._buffer_dir.mkdir(parents=True, exist_ok=True)
                self._initialized = True
            except Exception as e:
                logger.warning(f"Failed to create buffer directory: {e}")

    def write(self, data: list[Any]) -> bool:
        """Write data to the buffer.
        
        Args:
            data: List of items to buffer
        
        Returns:
            True if write was successful
        """
        self._ensure_initialized()
        
        # Check current buffer size
        current_size = self._get_total_size()
        if current_size >= self._max_size_bytes:
            logger.warning("Buffer full, dropping data")
            self._cleanup_oldest()
        
        try:
            filename = f"batch_{int(time.time() * 1000)}.json"
            filepath = self._buffer_dir / filename
            
            with open(filepath, "w") as f:
                json.dump({
                    "timestamp": time.time(),
                    "data": data,
                }, f)
            
            logger.debug(f"Buffered {len(data)} items to {filename}")
            return True
        except Exception as e:
            logger.error(f"Failed to write to buffer: {e}")
            return False

    def read_all(self) -> list[tuple[Path, list[Any]]]:
        """Read all buffered data.
        
        Returns:
            List of (filepath, data) tuples
        """
        self._ensure_initialized()
        
        results: list[tuple[Path, list[Any]]] = []
        
        try:
            for filepath in sorted(self._buffer_dir.glob("batch_*.json")):
                try:
                    with open(filepath) as f:
                        content = json.load(f)
                    
                    # Check TTL
                    if time.time() - content["timestamp"] > self._ttl_seconds:
                        filepath.unlink()
                        logger.debug(f"Removed expired buffer file: {filepath.name}")
                        continue
                    
                    results.append((filepath, content["data"]))
                except Exception as e:
                    logger.warning(f"Failed to read buffer file {filepath}: {e}")
        except Exception as e:
            logger.error(f"Failed to list buffer files: {e}")
        
        return results

    def delete(self, filepath: Path) -> bool:
        """Delete a buffer file after successful transmission.
        
        Args:
            filepath: Path to the buffer file
        
        Returns:
            True if deletion was successful
        """
        try:
            filepath.unlink()
            logger.debug(f"Deleted buffer file: {filepath.name}")
            return True
        except Exception as e:
            logger.warning(f"Failed to delete buffer file {filepath}: {e}")
            return False

    def clear(self) -> int:
        """Clear all buffered data.
        
        Returns:
            Number of files deleted
        """
        self._ensure_initialized()
        
        count = 0
        try:
            for filepath in self._buffer_dir.glob("batch_*.json"):
                try:
                    filepath.unlink()
                    count += 1
                except Exception:
                    pass
        except Exception as e:
            logger.error(f"Failed to clear buffer: {e}")
        
        return count

    def _get_total_size(self) -> int:
        """Get total size of all buffer files in bytes."""
        total = 0
        try:
            for filepath in self._buffer_dir.glob("batch_*.json"):
                total += filepath.stat().st_size
        except Exception:
            pass
        return total

    def _cleanup_oldest(self) -> None:
        """Remove oldest buffer files to make room."""
        try:
            files = sorted(
                self._buffer_dir.glob("batch_*.json"),
                key=lambda p: p.stat().st_mtime
            )
            
            # Remove oldest 25%
            to_remove = max(1, len(files) // 4)
            for filepath in files[:to_remove]:
                try:
                    filepath.unlink()
                    logger.debug(f"Removed old buffer file: {filepath.name}")
                except Exception:
                    pass
        except Exception as e:
            logger.warning(f"Failed to cleanup buffer: {e}")

    def cleanup_expired(self) -> int:
        """Remove expired buffer files.
        
        Returns:
            Number of files removed
        """
        self._ensure_initialized()
        
        count = 0
        now = time.time()
        
        try:
            for filepath in self._buffer_dir.glob("batch_*.json"):
                try:
                    with open(filepath) as f:
                        content = json.load(f)
                    
                    if now - content["timestamp"] > self._ttl_seconds:
                        filepath.unlink()
                        count += 1
                except Exception:
                    pass
        except Exception as e:
            logger.warning(f"Failed to cleanup expired files: {e}")
        
        return count

    @property
    def file_count(self) -> int:
        """Get number of buffer files."""
        try:
            return len(list(self._buffer_dir.glob("batch_*.json")))
        except Exception:
            return 0

    @property
    def total_size_bytes(self) -> int:
        """Get total size of buffer in bytes."""
        return self._get_total_size()

