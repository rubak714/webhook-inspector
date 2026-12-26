# Incident 2: the body that grew 900 times

| | |
|---|---|
| Found | 26 December 2026, by asking what the worst possible JSON would look like |
| Effect | opening one request could fill the memory of the server |
| Fixed in | [`38cdf95`](https://github.com/rubak714/webhook-inspector/commit/38cdf95) |

**Expected.** A body of at most 1 MB is harmless.

**Observed.** A body of 100 kB became 90 MB when it was formatted for reading:

| Nesting | Body | Formatted view |
|---|---|---|
| 100 levels | 100 kB | 10 MB |
| 400 levels | 100 kB | 40 MB |
| 900 levels | 100 kB | 90 MB |

**Cause.** Formatting puts every value on its own line and indents it. At 900 levels, each small number gets
1,800 spaces in front of it. Anybody who knows the hook address could send such a body.

**Repair.** The formatted view stops at 5 MB, and the raw body is shown instead. The formatter now moves only
whitespace. This also repaired a second defect: a price of `10.00` was shown as `10.0`.

**Lesson.** A limit for what comes in is not a limit for what I make out of it. For the same reason, unpacking
gzip got a limit from the beginning.
