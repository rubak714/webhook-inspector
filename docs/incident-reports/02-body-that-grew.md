# Incident 2: the body that grew 900 times

<table>
<tr><th width="280" align="left">In short</th><th width="560" align="left">What happened</th></tr>
<tr><td>Found</td><td>26 December 2026, by asking what the worst possible JSON would look like</td></tr>
<tr><td>Effect</td><td>opening one request could fill the memory of the server</td></tr>
<tr><td>Fixed in</td><td><a href="https://github.com/rubak714/webhook-inspector/commit/38cdf95"><code>38cdf95</code></a></td></tr>
</table>

**Expected.** A body of at most 1 MB is harmless.

**Observed.** A body of 100 kB became 90 MB when it was formatted for reading:

<table>
<tr><th width="180" align="left">Nesting</th><th width="330" align="left">Body</th><th width="330" align="left">Formatted view</th></tr>
<tr><td>100 levels</td><td>100 kB</td><td>10 MB</td></tr>
<tr><td>400 levels</td><td>100 kB</td><td>40 MB</td></tr>
<tr><td>900 levels</td><td>100 kB</td><td>90 MB</td></tr>
</table>

**Cause.** Formatting puts every value on its own line and indents it. At 900 levels, each small number gets
1,800 spaces in front of it. Anybody who knows the hook address could send such a body.

**Repair.** The formatted view stops at 5 MB, and the raw body is shown instead. The formatter now moves only
whitespace. This also repaired a second defect: a price of `10.00` was shown as `10.0`.

**Lesson.** A limit for what comes in is not a limit for what I make out of it. For the same reason, unpacking
gzip got a limit from the beginning.
