"""Numbers for the overview of one inspector."""

import time
from collections import Counter

from .services import recognise
from .store import Captured

MINUTES = 60


def overview(requests: list[Captured]) -> dict:
    now = time.time()
    per_minute = [0] * MINUTES  # the last one is the current minute
    for request in requests:
        age = int(now // 60 - request.received_at // 60)
        if 0 <= age < MINUTES:
            per_minute[MINUTES - 1 - age] += 1
    services = Counter(recognise(request)[0] or "Unknown sender" for request in requests)
    return {
        "total": len(requests),
        "bytes": sum(request.size for request in requests),
        "largest": max((request.size for request in requests), default=0),
        "repeats": sum(request.attempt > 1 for request in requests),
        "per_minute": per_minute,
        "methods": Counter(request.method for request in requests).most_common(),
        "services": services.most_common(),
    }
