# Incident 1: the tab that closed at the wrong moment

| | |
|---|---|
| Found | 25 December 2026, by the first test run on GitHub |
| Effect | an error in the server when a page was closed. No request was lost |
| Fixed in | [`3e3fd67`](https://github.com/rubak714/webhook-inspector/commit/3e3fd67) |

**Expected.** Closing a page ends its live connection quietly.

**Observed.** On GitHub one test failed with `CancelledError`. The same test had passed on the computer where
it was written.

**Investigation.** The test was repeated 48 times, and 30 of these runs failed. So it was not GitHub, and the
green result before was luck. The live connection used two tasks, one to send and one to notice that the
page is gone. Cleaning them up by hand could collide with the cancellation that came from outside.

**Cause.** Two ways of cancelling tasks were mixed.

**Repair.** Both tasks now belong to one group, which ends them together. The code became shorter. The
affected tests then passed 100 times in a row.

**Lesson.** A test that fails sometimes is telling the truth sometimes. Pressing "run again" would have
hidden it.
