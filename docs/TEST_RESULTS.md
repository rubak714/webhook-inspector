# 🧪 Test results

Run by Claude on 27 December 2026, version 0.3.0. GitHub repeats the automatic parts on every push to `main`.

## Automatic tests

`uv run pytest`: all passed, on Linux and Windows, with Python 3.11 and 3.13. The browser tests run on
Linux only.

<table>
<tr><th width="280" align="left">File</th><th width="560" align="left">What it checks</th></tr>
<tr><td><a href="../tests/test_capture.py">test_capture.py</a></td><td>every method, exact bytes, exact path, duplicate headers, limits, custom replies, export</td></tr>
<tr><td><a href="../tests/test_bodies.py">test_bodies.py</a></td><td>JSON layout, forms with files, gzip, growing bodies</td></tr>
<tr><td><a href="../tests/test_signatures.py">test_signatures.py</a></td><td>five providers, wrong secrets, changed bodies, old requests, explanations</td></tr>
<tr><td><a href="../tests/test_services.py">test_services.py</a></td><td>senders and retries</td></tr>
<tr><td><a href="../tests/test_security.py">test_security.py</a></td><td>who can read what, HTML from strangers, shell injection with a real Bash</td></tr>
<tr><td><a href="../tests/test_live.py">test_live.py</a></td><td>live updates, forwarding between two real servers, a restart, a crash</td></tr>
<tr><td><a href="../tests/test_store.py">test_store.py</a></td><td>a database of the first version is upgraded without loss</td></tr>
<tr><td><a href="../tests/test_page.py">test_page.py</a></td><td>the page has every element its script needs, and no unsafe function</td></tr>
<tr><td><a href="../tests/test_overview.py">test_overview.py</a></td><td>the numbers add up</td></tr>
<tr><td><a href="../tests/test_browser.py">test_browser.py</a></td><td>the page in a real Chromium: live updates, HTML from strangers, signature check, every button can be clicked</td></tr>
<tr><td><a href="../tests/test_cli.py">test_cli.py</a></td><td>the log hides the secret ID</td></tr>
<tr><td><a href="../tests/test_experiments.py">test_experiments.py</a></td><td>the experiment still gives the same answer, the game can be solved</td></tr>
<tr><td><a href="../tests/test_documents.py">test_documents.py</a></td><td>every link between the documents works, all tables have the same width</td></tr>
</table>

The signature tests for GitHub, Slack and Standard Webhooks use the examples these providers have published.
For Stripe and Shopify there was no example with a secret, so the test signs its own.

## Other checks

<table>
<tr><th width="180" align="left">Check</th><th width="330" align="left">Where</th><th width="330" align="left">Result</th></tr>
<tr><td><a href="results.md">Drill</a>: crash, stalled senders, hostile bodies</td><td>GitHub, on every push</td><td>passed</td></tr>
<tr><td>Docker: build, store, replace the container, read again</td><td>GitHub, on every push</td><td>passed</td></tr>
<tr><td>More of the page: filter, keyboard, export, phone size</td><td>once, on 26 December, with an automated Chromium</td><td>passed, after the <a href="FOOTPRINTS.md#-the-failure-museum">purple bar</a> was repaired</td></tr>
</table>

## Not tested

- a real service on the internet
- Firefox, Safari and a real phone
- macOS
- the [GitHub guide](guides/github-webhook.md) from beginning to end
