# Incident 1: the tab that closed at the wrong moment

<table>
<tr><th width="280" align="left">In short</th><th width="560" align="left">What happened</th></tr>
<tr><td>Found</td><td>25 December 2026, by the first test run on GitHub</td></tr>
<tr><td>Effect</td><td>an error in the server when a page was closed. No request was lost</td></tr>
<tr><td>Fixed in</td><td><a href="https://github.com/rubak714/webhook-inspector/commit/3e3fd67"><code>3e3fd67</code></a></td></tr>
</table>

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
