"""In-memory fan-out from the capture route to open WebSockets."""

import asyncio
from collections import defaultdict
from collections.abc import Iterator
from contextlib import contextmanager

QUEUE_SIZE = 200


class Hub:
    def __init__(self) -> None:
        self._subscribers: dict[int, set[asyncio.Queue]] = defaultdict(set)

    @contextmanager
    def subscribe(self, bin_id: int) -> Iterator[asyncio.Queue]:
        queue: asyncio.Queue = asyncio.Queue(QUEUE_SIZE)
        self._subscribers[bin_id].add(queue)
        try:
            yield queue
        finally:
            self._subscribers[bin_id].discard(queue)
            if not self._subscribers[bin_id]:
                del self._subscribers[bin_id]

    def publish(self, bin_id: int, message: dict) -> None:
        """Never waits. A client too slow to keep up is told to reconnect and catch up."""
        for queue in self._subscribers.get(bin_id, ()):
            if queue.full():
                while not queue.empty():
                    queue.get_nowait()
                queue.put_nowait(None)
            else:
                queue.put_nowait(message)
