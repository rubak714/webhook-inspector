# 🤝 AI assistance

I say this openly, so that nobody has to guess: an AI assistant, Claude, did most of the building. This page
separates what is mine, what is not, and what I still have to check.

## Who did what

<table>
<tr><th width="240" align="left">Part</th><th width="150" align="left">Me</th><th width="150" align="left">AI assistance</th><th width="150" align="left">Tested by</th><th width="150" align="left">Reviewed by me</th></tr>
<tr><td>Topic: a webhook inspector</td><td>chose it from a <a href="https://positive-bike-4d9.notion.site/7-Coding-Projects-You-Can-Start-Friday-and-Finish-by-Sunday-434d86ed222e81e2b2a5d24d654f8114">public guide</a></td><td></td><td></td><td>yes, own choice</td></tr>
<tr><td>Going further than the guide</td><td>asked for it</td><td>Claude chose the additions</td><td></td><td>not yet</td></tr>
<tr><td>Coding rules in <a href="../CLAUDE.md">CLAUDE.md</a></td><td>chose them</td><td>Claude checked the code against them</td><td></td><td>yes, own choice</td></tr>
<tr><td>Structure of these documents</td><td>asked for the pattern of my <a href="https://github.com/rubak714/measurement-monitoring-lab">measurement lab</a></td><td>Claude applied it</td><td></td><td>yes, own request</td></tr>
<tr><td>Rule: say openly who did what</td><td>set it</td><td></td><td></td><td>yes, own rule</td></tr>
<tr><td>Architecture and <a href="TECHNICAL_DECISIONS.md">decisions</a></td><td></td><td>Claude</td><td>drill</td><td>not yet</td></tr>
<tr><td>Python, JavaScript, Docker and CI</td><td></td><td>Claude</td><td>automatic tests, drill</td><td>not yet</td></tr>
<tr><td>Tests, drill, experiments, detective game</td><td></td><td>Claude</td><td>they run on GitHub</td><td>not yet</td></tr>
<tr><td><a href="incident-reports/README.md">Incident reports</a></td><td></td><td>Claude found, repaired and wrote them</td><td>tests for each defect</td><td>not yet</td></tr>
<tr><td>Documents, diagrams, screenshots</td><td></td><td>Claude</td><td>links are tested</td><td>not yet</td></tr>
<tr><td><a href="LEARNING_JOURNAL.md">Own runs on an own computer</a></td><td>open</td><td>guide by Claude</td><td></td><td>not yet</td></tr>
</table>

"Not yet" is not modesty. It changes only when I have really read or run that part.

## What came from the guide

<table>
<tr><th width="280" align="left">From the guide</th><th width="560" align="left">Added on top</th></tr>
<tr><td>a unique URL that accepts five methods</td><td>two more methods, any path, separate addresses to send and to read</td></tr>
<tr><td>method, path, headers, body and time in SQLite</td><td>raw bytes, upgrades of old databases, limits, clean-up</td></tr>
<tr><td>a page with the newest requests first, everything escaped</td><td>overview, filter, sender, retries, files in forms, dark mode</td></tr>
<tr><td>live updates over WebSockets (its stretch goal)</td><td>catching up after a lost connection</td></tr>
<tr><td></td><td>signature check with an explanation, forwarding, custom replies, copy as curl, export</td></tr>
</table>

## What "tested" means here

Automatic tests show that the code does what Claude expected. They do not show that a person understood it.
That is why the two columns are separate.

The texts here are written in my voice. Claude drafted them.
