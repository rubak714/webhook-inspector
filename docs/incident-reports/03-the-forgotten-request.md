# Incident 3: the request that was never forwarded

| | |
|---|---|
| Found | 26 December 2026, by the first run of the [drill](../results.md) |
| Effect | after a crash of the server, one request could be missing in the local app |
| Fixed in | the commit "forward a request again when the server dies while it is being read" |

**Expected.** The server is killed while the forward command is connected. After the restart it catches up,
and all 60 requests arrive.

**Observed.**

```
FAIL  Server killed while forwarding: requests forwarded: 59 of 60, 59 deliveries
```

An earlier test with a restart had always passed. It restarted the server politely, not in the middle of a
request.

**Investigation.** The missing request was stored in the inspector. So it was not lost on arrival, and the
forward command must have skipped it.

**Cause.** The command noted "42 is done" and then fetched request 42. When the server died between these two
steps, the command came back and asked for everything after 42.

**Repair.** Two lines changed places: first forward, then note it. A new test lets the server disappear at
exactly this moment. It failed before the change and passes now.

**Lesson.** Note that something is done only after it is done. And a friendly restart is not a crash.
