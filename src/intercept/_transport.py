"""HTTP transport layer for the Intercept SDK."""

from __future__ import annotations

import asyncio
import gzip
import logging
import threading
import time
from typing import TYPE_CHECKING, Any

import httpx

from ._batcher import AsyncBatchQueue, BatchQueue
from ._buffer import OfflineBuffer
from ._serializer import serialize_for_api

if TYPE_CHECKING:
    from ._config import InterceptConfig

logger = logging.getLogger("intercept")

# Retryable status codes
RETRYABLE_STATUS_CODES = {429, 500, 502, 503, 504}

# Retry delays (exponential backoff)
RETRY_DELAYS = [1, 2, 4, 8, 16]


class Transport:
    """Synchronous HTTP transport with batching and retry logic."""

    def __init__(self, config: "InterceptConfig") -> None:
        """Initialize the transport.
        
        Args:
            config: SDK configuration
        """
        self._config = config
        self._base_url = config.base_url.rstrip("/")
        self._api_key = config.api_key
        
        self._client: httpx.Client | None = None
        self._buffer = OfflineBuffer()
        self._batch_queue = BatchQueue(
            batch_size=config.transport.batch_size,
            flush_interval=config.transport.flush_interval,
            max_queue_size=config.transport.max_queue_size,
            on_flush=self._send_batch,
        )
        self._started = False

    def start(self) -> None:
        """Start the transport."""
        if self._started:
            return
        
        self._client = httpx.Client(
            timeout=httpx.Timeout(self._config.transport.timeout),
            limits=httpx.Limits(
                max_connections=self._config.transport.max_connections,
                max_keepalive_connections=self._config.transport.max_connections,
            ),
        )
        self._batch_queue.start()
        self._started = True
        
        # Try to send any buffered data
        self._flush_buffer()
        
        logger.debug("Transport started")

    def stop(self, timeout: float = 5.0) -> None:
        """Stop the transport.
        
        Args:
            timeout: Maximum seconds to wait for shutdown
        """
        if not self._started:
            return
        
        self._batch_queue.stop(timeout=timeout)
        if self._client:
            self._client.close()
            self._client = None
        self._started = False
        logger.debug("Transport stopped")

    def send(self, data: Any) -> None:
        """Queue data for sending.
        
        Args:
            data: Data to send (will be batched)
        """
        if not self._started:
            self.start()
        self._batch_queue.add(data)

    def flush(self) -> None:
        """Force flush the batch queue."""
        self._batch_queue.flush()

    def _send_batch(self, items: list[Any]) -> None:
        """Send a batch of items to the server.
        
        Args:
            items: List of items to send
        """
        if not items:
            return
        
        payload = serialize_for_api(items)
        
        # Compress if enabled
        headers = self._get_headers()
        body: bytes | str = payload
        if self._config.transport.compression == "gzip":
            body = gzip.compress(payload.encode("utf-8"))
            headers["Content-Encoding"] = "gzip"
        
        success = self._send_with_retry(
            f"{self._base_url}/api/v1/traces/batch",
            body,
            headers,
        )
        
        if not success:
            # Buffer for later retry
            self._buffer.write(items)

    def _send_with_retry(
        self,
        url: str,
        body: bytes | str,
        headers: dict[str, str],
    ) -> bool:
        """Send request with exponential backoff retry.
        
        Args:
            url: Request URL
            body: Request body
            headers: Request headers
        
        Returns:
            True if successful, False otherwise
        """
        if not self._client:
            return False
        
        for attempt, delay in enumerate(RETRY_DELAYS):
            try:
                response = self._client.post(url, content=body, headers=headers)
                
                if response.status_code < 400:
                    logger.debug(f"Successfully sent batch (attempt {attempt + 1})")
                    return True
                
                if response.status_code in RETRYABLE_STATUS_CODES:
                    logger.warning(
                        f"Retryable error {response.status_code}, "
                        f"retrying in {delay}s (attempt {attempt + 1})"
                    )
                    time.sleep(delay)
                    continue
                
                # Non-retryable error
                logger.error(f"Non-retryable error: {response.status_code}")
                return False
                
            except httpx.TimeoutException:
                logger.warning(f"Timeout, retrying in {delay}s (attempt {attempt + 1})")
                time.sleep(delay)
            except httpx.RequestError as e:
                logger.warning(f"Request error: {e}, retrying in {delay}s")
                time.sleep(delay)
            except Exception as e:
                logger.error(f"Unexpected error: {e}")
                return False
        
        logger.error("Max retries exceeded")
        return False

    def _get_headers(self) -> dict[str, str]:
        """Get request headers."""
        headers = {
            "Content-Type": "application/json",
            "User-Agent": "intercept-python/1.0.0",
        }
        if self._api_key:
            headers["Authorization"] = f"Bearer {self._api_key}"
        return headers

    def _flush_buffer(self) -> None:
        """Try to send any buffered data."""
        buffered = self._buffer.read_all()
        for filepath, data in buffered:
            payload = serialize_for_api(data)
            headers = self._get_headers()
            
            if self._send_with_retry(
                f"{self._base_url}/api/v1/traces/batch",
                payload,
                headers,
            ):
                self._buffer.delete(filepath)


class AsyncTransport:
    """Asynchronous HTTP transport with batching and retry logic."""

    def __init__(self, config: "InterceptConfig") -> None:
        """Initialize the async transport.
        
        Args:
            config: SDK configuration
        """
        self._config = config
        self._base_url = config.base_url.rstrip("/")
        self._api_key = config.api_key
        
        self._client: httpx.AsyncClient | None = None
        self._buffer = OfflineBuffer()
        self._batch_queue = AsyncBatchQueue(
            batch_size=config.transport.batch_size,
            flush_interval=config.transport.flush_interval,
            max_queue_size=config.transport.max_queue_size,
            on_flush=self._send_batch,
        )
        self._started = False

    async def start(self) -> None:
        """Start the async transport."""
        if self._started:
            return
        
        self._client = httpx.AsyncClient(
            timeout=httpx.Timeout(self._config.transport.timeout),
            limits=httpx.Limits(
                max_connections=self._config.transport.max_connections,
                max_keepalive_connections=self._config.transport.max_connections,
            ),
        )
        await self._batch_queue.start()
        self._started = True
        
        # Try to send any buffered data
        asyncio.create_task(self._flush_buffer())
        
        logger.debug("Async transport started")

    async def stop(self, timeout: float = 5.0) -> None:
        """Stop the async transport.
        
        Args:
            timeout: Maximum seconds to wait for shutdown
        """
        if not self._started:
            return
        
        await self._batch_queue.stop(timeout=timeout)
        if self._client:
            await self._client.aclose()
            self._client = None
        self._started = False
        logger.debug("Async transport stopped")

    async def send(self, data: Any) -> None:
        """Queue data for sending.
        
        Args:
            data: Data to send (will be batched)
        """
        if not self._started:
            await self.start()
        await self._batch_queue.add(data)

    async def flush(self) -> None:
        """Force flush the batch queue."""
        await self._batch_queue.flush()

    async def _send_batch(self, items: list[Any]) -> None:
        """Send a batch of items to the server.
        
        Args:
            items: List of items to send
        """
        if not items:
            return
        
        payload = serialize_for_api(items)
        
        headers = self._get_headers()
        body: bytes | str = payload
        if self._config.transport.compression == "gzip":
            body = gzip.compress(payload.encode("utf-8"))
            headers["Content-Encoding"] = "gzip"
        
        success = await self._send_with_retry(
            f"{self._base_url}/api/v1/traces/batch",
            body,
            headers,
        )
        
        if not success:
            self._buffer.write(items)

    async def _send_with_retry(
        self,
        url: str,
        body: bytes | str,
        headers: dict[str, str],
    ) -> bool:
        """Send request with exponential backoff retry.
        
        Args:
            url: Request URL
            body: Request body
            headers: Request headers
        
        Returns:
            True if successful, False otherwise
        """
        if not self._client:
            return False
        
        for attempt, delay in enumerate(RETRY_DELAYS):
            try:
                response = await self._client.post(url, content=body, headers=headers)
                
                if response.status_code < 400:
                    logger.debug(f"Successfully sent batch (attempt {attempt + 1})")
                    return True
                
                if response.status_code in RETRYABLE_STATUS_CODES:
                    logger.warning(
                        f"Retryable error {response.status_code}, "
                        f"retrying in {delay}s (attempt {attempt + 1})"
                    )
                    await asyncio.sleep(delay)
                    continue
                
                logger.error(f"Non-retryable error: {response.status_code}")
                return False
                
            except httpx.TimeoutException:
                logger.warning(f"Timeout, retrying in {delay}s (attempt {attempt + 1})")
                await asyncio.sleep(delay)
            except httpx.RequestError as e:
                logger.warning(f"Request error: {e}, retrying in {delay}s")
                await asyncio.sleep(delay)
            except Exception as e:
                logger.error(f"Unexpected error: {e}")
                return False
        
        logger.error("Max retries exceeded")
        return False

    def _get_headers(self) -> dict[str, str]:
        """Get request headers."""
        headers = {
            "Content-Type": "application/json",
            "User-Agent": "intercept-python/1.0.0",
        }
        if self._api_key:
            headers["Authorization"] = f"Bearer {self._api_key}"
        return headers

    async def _flush_buffer(self) -> None:
        """Try to send any buffered data."""
        buffered = self._buffer.read_all()
        for filepath, data in buffered:
            payload = serialize_for_api(data)
            headers = self._get_headers()
            
            if await self._send_with_retry(
                f"{self._base_url}/api/v1/traces/batch",
                payload,
                headers,
            ):
                self._buffer.delete(filepath)

