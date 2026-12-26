"""Is the lock around "store, then publish" really needed?

    uv run python experiments/publish_order.py

A page that has seen request 7 asks for "everything after 7" when it reconnects. If 7 is announced
before 6, and the connection drops in between, nobody ever asks for 6. This counts how often a
request is announced after a newer one: as it is, and when the storing thread is held up for a
moment after storing, as a busy computer might do.
"""

import asyncio
import contextlib
import random
import tempfile
import time
from pathlib import Path

from fastapi.concurrency import run_in_threadpool

from webhook_inspector.store import Store

REQUESTS = 1000
EMPTY = {"method": "POST", "path": "", "query": "", "headers": [], "client": "", "body": b"x"}


async def announced_too_late(
    store: Store, lock: contextlib.AbstractAsyncContextManager, longest_pause: float
) -> int:
    bin_id = store.create_bin().id
    announced: list[int] = []

    def add() -> int:
        stored = store.add_request(bin_id, **EMPTY)
        if longest_pause:
            time.sleep(random.uniform(0, longest_pause))
        return stored.id

    async def capture() -> None:
        async with lock:
            announced.append(await run_in_threadpool(add))

    await asyncio.gather(*(capture() for _ in range(REQUESTS)))
    newest = late = 0
    for request_id in announced:
        late += request_id < newest
        newest = max(newest, request_id)
    return late


async def main() -> None:
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
        store = Store(str(Path(folder) / "order.db"), REQUESTS)
        for name, pause in (("as it is", 0), ("held up for 0 to 2 ms", 0.002)):
            without = await announced_too_late(store, contextlib.nullcontext(), pause)
            with_lock = await announced_too_late(store, asyncio.Lock(), pause)
            print(f"{name}: {without} of {REQUESTS} too late without the lock, {with_lock} with it")
        store.close()


if __name__ == "__main__":
    asyncio.run(main())
