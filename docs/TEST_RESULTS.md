# 🧪 Test results

Run by Claude on 26 December 2026, version 0.2.0. GitHub repeats the automatic parts on every push to `main`.

## Automatic tests

`uv run pytest`: all passed, on Linux and Windows, with Python 3.11 and 3.13.

| File | What it checks |
|---|---|
| [test_capture.py](../tests/test_capture.py) | every method, exact bytes, exact path, duplicate headers, limits, custom replies, export |
| [test_bodies.py](../tests/test_bodies.py) | JSON layout, forms with files, gzip, growing bodies |
| [test_signatures.py](../tests/test_signatures.py) | five providers, wrong secrets, changed bodies, old requests, explanations |
| [test_services.py](../tests/test_services.py) | senders and retries |
| [test_security.py](../tests/test_security.py) | who can read what, HTML from strangers, shell injection with a real Bash |
| [test_live.py](../tests/test_live.py) | live updates, forwarding between two real servers, a restart, a crash |
| [test_store.py](../tests/test_store.py) | a database of the first version is upgraded without loss |
| [test_page.py](../tests/test_page.py) | the page has every element its script needs, and no unsafe function |
| [test_overview.py](../tests/test_overview.py) | the numbers add up |
| [test_cli.py](../tests/test_cli.py) | the log hides the secret ID |
| [test_experiments.py](../tests/test_experiments.py) | the experiment still gives the same answer, the game can be solved |
| [test_documents.py](../tests/test_documents.py) | every link between the documents works |

The signature tests for GitHub, Slack and Standard Webhooks use the examples these providers have published.
For Stripe and Shopify there was no example with a secret, so the test signs its own.

## Other checks

| Check | Where | Result |
|---|---|---|
| [Drill](results.md): crash, stalled senders, hostile bodies | GitHub, on every push | passed |
| Docker: build, store, replace the container, read again | GitHub, on every push | passed |
| Page in a real browser: hostile HTML, overview, filter, keyboard, export, phone size | by hand with an automated Chromium | passed, after the [purple bar](FOOTPRINTS.md#-the-failure-museum) was repaired |

## Not tested

- a real service on the internet
- Firefox, Safari and a real phone
- macOS
- the [GitHub guide](guides/github-webhook.md) from beginning to end
