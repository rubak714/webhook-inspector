# 📊 Results

Measured by Claude on 26 and 27 December 2026, on a cloud computer with 4 cores and Linux.

## The drill

```bash
uv run python scripts/drill.py
```

It starts its own servers and breaks them. The script writes this table, nobody types it:

<!-- drill:start -->
<table>
<tr><th width="280" align="left">Test</th><th width="560" align="left">Result</th></tr>
<tr><td>Server killed while busy: answered messages</td><td>202 of 202 still there</td></tr>
<tr><td>Server killed while forwarding: messages passed on</td><td>60 of 60, 60 deliveries</td></tr>
<tr><td>50 stuck senders: waiting time for everybody else</td><td>1 ms (median)</td></tr>
<tr><td>Dangerous messages stored and shown</td><td>14 of 14, slowest view 0.12 s</td></tr>
<tr><td>Message at the size limit, and one byte over</td><td>answers 200 and 413</td></tr>
<tr><td>Signature checks, right and wrong ones</td><td>22 of 22 correct</td></tr>
</table>
<!-- drill:end -->

GitHub repeats the drill on every push. What each line means:

<table>
<tr><th width="280" align="left">Test</th><th width="560" align="left">What happens</th></tr>
<tr><td>Killed while busy</td><td>20 senders are busy when the process is killed. Every request that got an answer must be stored</td></tr>
<tr><td>Killed while forwarding</td><td>the forward command loses its server and has to catch up, in order and without copies</td></tr>
<tr><td>Stuck senders</td><td>50 connections stop in the middle of a body. Everybody else must still be served</td></tr>
<tr><td>Dangerous messages</td><td>deep nesting, a zip bomb, broken characters, 18,000 form fields and more</td></tr>
<tr><td>Size limit</td><td>1,000,000 bytes are accepted, 1,000,001 are not</td></tr>
<tr><td>Signatures</td><td>right secret, wrong secret, changed body, old timestamp</td></tr>
</table>

## Speed

```bash
uv run webhook-inspector serve
uv run python scripts/bench.py http://localhost:8000
```

Four runs, each with 5,000 requests of 914 bytes from 20 senders:

<table>
<tr><th width="180" align="left">What</th><th width="330" align="left">Lowest run</th><th width="330" align="left">Highest run</th></tr>
<tr><td>Requests per second</td><td>524</td><td>584</td></tr>
<tr><td>Requests that reached the page live</td><td>5,000 of 5,000</td><td>5,000 of 5,000</td></tr>
<tr><td>From sending to the live update, median</td><td>16 ms</td><td>18 ms</td></tr>
<tr><td>From sending to the live update, 95 of 100 are faster than</td><td>105 ms</td><td>115 ms</td></tr>
</table>

The senders ran on the same computer, so they took part of its power.

## What these numbers do not say

- They come from one cloud computer. Another computer gives other numbers.
- The code and the drill were written together. The drill shows that the known dangers are handled, not that
  there are no unknown ones.
- Killing the process is not the same as cutting the power, see [limits](LIMITATIONS.md).
