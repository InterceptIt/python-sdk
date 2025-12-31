"""Batch queue for efficient span transmission."""

from __future__ import annotations

import asyncio
import logging
import threading
import time
from collections import deque
from typing import TYPE_CHECKING, Any, Callable

if TYPE_CHECKING:
    from .types import Span, Trace

logger = logging.getLogger("intercept")


class BatchQueue:
    """Thread-safe queue that batches items for efficient processing."""

    def __init__(
        self,
        batch_size: int = 100,
        flush_interval: float = 5.0,
        max_queue_size: int = 10000,
        on_flush: Callable[[list[Any]], None] | None = None,
    ) -> None:
        """Initialize the batch queue.
        
        Args:
            batch_size: Maximum items per batch
            flush_interval: Seconds between automatic flushes
            max_queue_size: Maximum queue size before dropping items
            on_flush: Callback function to handle batches
        """
        self._batch_size = batch_size
        self._flush_interval = flush_interval
        self._max_queue_size = max_queue_size
        self._on_flush = on_flush
        
        self._queue: deque[Any] = deque(maxlen=max_queue_size)
        self._lock = threading.Lock()
        self._shutdown = threading.Event()
        self._flush_thread: threading.Thread | None = None
        self._started = False

    def start(self) -> None:
        """Start the background flush thread."""
        if self._started:
            return
        
        self._started = True
        self._shutdown.clear()
        self._flush_thread = threading.Thread(target=self._flush_loop, daemon=True)
        self._flush_thread.start()
        logger.debug("Batch queue started")

    def stop(self, timeout: float = 5.0) -> None:
        """Stop the background flush thread and flush remaining items.
        
        Args:
            timeout: Maximum seconds to wait for shutdown
        """
        if not self._started:
            return
        
        self._shutdown.set()
        if self._flush_thread and self._flush_thread.is_alive():
            self._flush_thread.join(timeout=timeout)
        
        # Final flush
        self.flush()
        self._started = False
        logger.debug("Batch queue stopped")

    def add(self, item: Any) -> bool:
        """Add an item to the queue.
        
        Args:
            item: Item to add
        
        Returns:
            True if added successfully, False if queue is full
        """
        with self._lock:
            if len(self._queue) >= self._max_queue_size:
                logger.warning("Batch queue full, dropping item")
                return False
            self._queue.append(item)
            
            # Trigger immediate flush if batch is full
            if len(self._queue) >= self._batch_size:
                self._trigger_flush()
            
            return True

    def flush(self) -> list[Any]:
        """Manually flush the queue and return flushed items.
        
        Returns:
            List of items that were flushed
        """
        with self._lock:
            items = list(self._queue)
            self._queue.clear()
        
        if items and self._on_flush:
            try:
                self._on_flush(items)
            except Exception as e:
                logger.error(f"Error in flush callback: {e}")
        
        return items

    def _trigger_flush(self) -> None:
        """Trigger an immediate flush (called from add when batch is full)."""
        items = list(self._queue)
        self._queue.clear()
        
        if items and self._on_flush:
            # Run in separate thread to not block add()
            threading.Thread(target=self._on_flush, args=(items,), daemon=True).start()

    def _flush_loop(self) -> None:
        """Background loop that flushes periodically."""
        while not self._shutdown.is_set():
            time.sleep(self._flush_interval)
            if not self._shutdown.is_set():
                self.flush()

    @property
    def size(self) -> int:
        """Get current queue size."""
        with self._lock:
            return len(self._queue)

    @property
    def is_empty(self) -> bool:
        """Check if queue is empty."""
        return self.size == 0


class AsyncBatchQueue:
    """Async-safe batch queue for use in async contexts."""

    def __init__(
        self,
        batch_size: int = 100,
        flush_interval: float = 5.0,
        max_queue_size: int = 10000,
        on_flush: Callable[[list[Any]], Any] | None = None,
    ) -> None:
        """Initialize the async batch queue.
        
        Args:
            batch_size: Maximum items per batch
            flush_interval: Seconds between automatic flushes
            max_queue_size: Maximum queue size before dropping items
            on_flush: Async callback function to handle batches
        """
        self._batch_size = batch_size
        self._flush_interval = flush_interval
        self._max_queue_size = max_queue_size
        self._on_flush = on_flush
        
        self._queue: asyncio.Queue[Any] = asyncio.Queue(maxsize=max_queue_size)
        self._items: list[Any] = []
        self._lock = asyncio.Lock()
        self._shutdown = asyncio.Event()
        self._flush_task: asyncio.Task[None] | None = None
        self._started = False

    async def start(self) -> None:
        """Start the background flush task."""
        if self._started:
            return
        
        self._started = True
        self._shutdown.clear()
        self._flush_task = asyncio.create_task(self._flush_loop())
        logger.debug("Async batch queue started")

    async def stop(self, timeout: float = 5.0) -> None:
        """Stop the background flush task and flush remaining items.
        
        Args:
            timeout: Maximum seconds to wait for shutdown
        """
        if not self._started:
            return
        
        self._shutdown.set()
        if self._flush_task:
            try:
                await asyncio.wait_for(self._flush_task, timeout=timeout)
            except asyncio.TimeoutError:
                self._flush_task.cancel()
        
        # Final flush
        await self.flush()
        self._started = False
        logger.debug("Async batch queue stopped")

    async def add(self, item: Any) -> bool:
        """Add an item to the queue.
        
        Args:
            item: Item to add
        
        Returns:
            True if added successfully, False if queue is full
        """
        async with self._lock:
            if len(self._items) >= self._max_queue_size:
                logger.warning("Async batch queue full, dropping item")
                return False
            self._items.append(item)
            
            if len(self._items) >= self._batch_size:
                await self._trigger_flush()
            
            return True

    async def flush(self) -> list[Any]:
        """Manually flush the queue and return flushed items.
        
        Returns:
            List of items that were flushed
        """
        async with self._lock:
            items = self._items.copy()
            self._items.clear()
        
        if items and self._on_flush:
            try:
                result = self._on_flush(items)
                if asyncio.iscoroutine(result):
                    await result
            except Exception as e:
                logger.error(f"Error in async flush callback: {e}")
        
        return items

    async def _trigger_flush(self) -> None:
        """Trigger an immediate flush."""
        items = self._items.copy()
        self._items.clear()
        
        if items and self._on_flush:
            asyncio.create_task(self._call_on_flush(items))

    async def _call_on_flush(self, items: list[Any]) -> None:
        """Call the on_flush callback."""
        try:
            result = self._on_flush(items)
            if asyncio.iscoroutine(result):
                await result
        except Exception as e:
            logger.error(f"Error in async flush callback: {e}")

    async def _flush_loop(self) -> None:
        """Background loop that flushes periodically."""
        while not self._shutdown.is_set():
            try:
                await asyncio.wait_for(
                    self._shutdown.wait(),
                    timeout=self._flush_interval
                )
            except asyncio.TimeoutError:
                await self.flush()

    @property
    def size(self) -> int:
        """Get current queue size."""
        return len(self._items)

    @property
    def is_empty(self) -> bool:
        """Check if queue is empty."""
        return self.size == 0

