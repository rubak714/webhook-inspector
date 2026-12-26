# 📊 Results

Measured by Claude on 26 December 2026, on a cloud computer with 4 cores and Linux.

## The drill

```bash
uv run python scripts/drill.py
```

It starts its own servers and breaks them. The script writes this table, nobody types it:

<!-- drill:start -->
| Test | Result |
|---|---|
| Server killed under load: answered requests | 203 of 203 still there |
| Server killed while forwarding: requests forwarded | 60 of 60, 60 deliveries |
| 50 stalled senders: answer to everybody else | 1 ms (median) |
| Hostile bodies stored and shown | 14 of 14, slowest view 0.12 s |
| Bodies at and one byte over the limit | answers 200 and 413 |
| Signature verdicts, right and wrong ones | 22 of 22 correct |
<!-- drill:end -->

GitHub repeats the drill on every push. What each line means:

| Test | What happens |
|---|---|
| Killed under load | 20 senders are busy when the process is killed. Every request that got an answer must be stored |
| Killed while forwarding | the forward command loses its server and has to catch up, in order and without copies |
| Stalled senders | 50 connections stop in the middle of a body. Everybody else must still be served |
| Hostile bodies | deep nesting, a zip bomb, broken characters, 18,000 form fields and more |
| Size limit | 1,000,000 bytes are accepted, 1,000,001 are not |
| Signatures | right secret, wrong secret, changed body, old timestamp |

## Speed

```bash
uv run webhook-inspector serve
uv run python scripts/bench.py http://localhost:8000
```

Four runs, each with 5,000 requests of 914 bytes from 20 senders:

| | Lowest run | Highest run |
|---|---|---|
| Requests per second | 524 | 584 |
| Requests that reached the page live | 5,000 of 5,000 | 5,000 of 5,000 |
| From sending to the live update, median | 16 ms | 18 ms |
| From sending to the live update, 95 of 100 are faster than | 105 ms | 115 ms |

The senders ran on the same computer, so they took part of its power.

## What these numbers do not say

- They come from one cloud computer. Another computer gives other numbers.
- The code and the drill were written together. The drill shows that the known dangers are handled, not that
  there are no unknown ones.
- Killing the process is not the same as cutting the power, see [limits](LIMITATIONS.md).
