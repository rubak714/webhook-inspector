# Webhook Inspector

**What did that webhook really send?** Get a URL, point a service at it, and watch every request arrive live.
Check its signature, see why it was refused, and pass it on to the app on your own computer.
FastAPI, SQLite and plain JavaScript, on one computer and for 0 €.

[![CI](https://github.com/rubak714/webhook-inspector/actions/workflows/ci.yml/badge.svg)](https://github.com/rubak714/webhook-inspector/actions/workflows/ci.yml)
![Python 3.11 to 3.13](https://img.shields.io/badge/python-3.11%20to%203.13-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLite-003B57?logo=sqlite&logoColor=white)
![WebSockets](https://img.shields.io/badge/live-WebSockets-BE185D)
![Docker](https://img.shields.io/badge/docker-compose-2496ED?logo=docker&logoColor=white)
![Linux and Windows](https://img.shields.io/badge/tested%20on-Linux%20%7C%20Windows-6D28D9)
![More than 120 tests pass](https://img.shields.io/badge/tests-120%2B%20passing-0aac23)
[![License: MIT](https://img.shields.io/badge/license-MIT-0F766E)](LICENSE)

![Overview of an inspector: four numbers, requests per minute, methods and senders](docs/screenshots/overview.png)

> [!IMPORTANT]
> **The senders in the pictures are invented.** A [demo script](scripts/demo.py) plays GitHub, Stripe and Shopify.
> An AI assistant wrote most of this project, and I say [exactly which parts](docs/AI_ASSISTANCE.md).

⏱️ **In a hurry?** Look at the [results](#-results), one [incident report](docs/incident-reports/03-the-forgotten-request.md)
and the [detective game](#-play-detective).

| 🔎 Understand | 🛠️ Use | ✅ Check |
|---|---|---|
| [The problem](#-the-problem) | [Start it](#-start-it) | [Results](#-results) |
| [How it works](#-how-it-works) | [Forward to my own app](#-forward-to-my-own-app) | [Tests](#-tests) |
| [Decisions](#-decisions-and-their-price) | [Troubleshooting](docs/TROUBLESHOOTING.md) | [Security](#-security) |
| [Engineering Footprints](#-rubaiyas-engineering-footprints) | [Play detective](#-play-detective) | [What went wrong](#-what-went-wrong-on-the-way) |
| [Webhooks in five minutes](docs/webhook-basics.md) | [A real GitHub webhook](docs/guides/github-webhook.md) | [Limits](#-limits-and-next-steps) |

## 🧭 The problem

A webhook is a doorbell between two computers: a service calls my address when something happens. When it does
not work, there is little to look at:

- The other side starts the call, so there is **nothing to click** and nothing to repeat.
- The sender says "failed" and **not why**.
- The request is **gone** a moment later.
- My own computer has **no public address**, so the service cannot reach the app I am writing.

**Goals:** keep every request exactly as it was sent, explain it, repeat it, and never lose one that got an
answer.

**Not a goal:** replacing the real receiver, storing customer data, or being a public service.

## 🧩 How it works

![Block diagram: senders, capture, SQLite, live hub, reader, page, forward command and the five questions about every request](docs/diagrams/how-it-works.svg)

| Part | Job |
|---|---|
| Capture | accepts any method and path, reads raw bytes, stops at 1 MB |
| SQLite | keeps the newest 500 requests of each inspector in one file |
| Live hub | tells open pages about new requests, in order |
| Page | list, overview, filter, body, headers, signature, custom replies |
| `forward` command | repeats each request, byte for byte, against an app on my computer |

From the doorbell to the repaired app:

![Workflow: arrive, store, announce, read, check, forward, fix, and forward again](docs/diagrams/workflow.svg)

Message sequences and the data model: [architecture](docs/ARCHITECTURE.md)

## 🚀 Start it

I need [uv](https://docs.astral.sh/uv/getting-started/installation/), which also brings Python.

```bash
git clone https://github.com/rubak714/webhook-inspector
cd webhook-inspector
uv sync
uv run webhook-inspector serve
```

Open <http://localhost:8000>, create a URL, and send twelve invented webhooks to it:

```bash
uv run python scripts/demo.py HOOK_URL
```

Their signing secret is `demo-secret`. Or send one by hand:

```bash
curl -d '{"event": "order.paid"}' -H 'Content-Type: application/json' HOOK_URL
```

With Docker it is `docker compose up --build`. Differences on Windows: [guide](docs/guides/windows.md)

## 🎨 What it looks like

| | |
|---|---|
| ![A repeated Stripe delivery with a valid signature](docs/screenshots/request.png) | ![A refused signature with the reason: a space around the secret](docs/screenshots/signature-explained.png) |
| **One request.** The sender, the retry and the valid signature | **A refused signature, with the reason.** The secret was copied with a space |
| ![Reply settings with status 503 and a delay of 5 seconds](docs/screenshots/replies.png) | ![The overview in dark mode](docs/screenshots/overview-dark.png) |
| **Custom replies.** Return an error or answer slowly, and watch the sender retry | **Dark mode** |

Claude took these pictures from the running app on a cloud computer. My own ones will be in the
[learning journal](docs/LEARNING_JOURNAL.md).

## 🔁 Forward to my own app

```bash
uv run webhook-inspector forward PAGE_URL --to http://localhost:3000/webhooks
```

`PAGE_URL` is the secret address of the page (`/b/...`), not the hook URL. While I repair my app, I can repeat
the same request as often as I like:

```bash
uv run webhook-inspector forward PAGE_URL --to http://localhost:3000/webhooks --id 42
```

If the inspector is away for a while, the command waits, catches up, and leaves nothing out.

<details>
<summary>⚙️ Settings and limits</summary>

| Variable | Default | Meaning |
|---|---|---|
| `WI_DB_PATH` | `webhooks.db` | the SQLite file |
| `WI_PUBLIC_URL` | taken from the request | the address shown on the page, for example behind a tunnel |

Bodies over 1 MB get the answer 413 and are not stored. Each inspector keeps its newest 500 requests and is
deleted after 7 days without any.

</details>

## 🔍 Play detective

One refused signature, six suspects, seven clues:

```bash
uv run python scripts/mystery.py
```

```
Somebody calls: "Your endpoint refuses our webhook. Can you have a look?"

  1  Read the headers
  2  Compare the signatures
  3  Look at the raw body
  4  Ask the sender what was signed
  5  Look at the configured secret
  6  Ask the sender for the secret
  7  Look at the clock
  8  I know what it is
```

Be careful: sometimes nothing is wrong.

## 📊 Results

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

The [drill](scripts/drill.py) writes these numbers, nobody types them. In a separate measurement the inspector
handled 524 to 584 requests per second, and all of them reached the page live. What the numbers mean, and what
they do not say: [results](docs/results.md)

## 🧪 Tests

| Level | What it checks | Command |
|---|---|---|
| Unit | bytes, signatures, limits, links in the documents | `uv run pytest` |
| Security | HTML from strangers, shell injection, who may read what | part of `pytest` |
| Whole system | crashes, stalled senders, hostile bodies | `uv run python scripts/drill.py` |
| Docker | the data survives a new container | runs on GitHub |

GitHub runs all of them on every push to `main`, the unit tests on Linux and Windows. What was not tested:
[test results](docs/TEST_RESULTS.md)

## 👣 Rubaiya's Engineering Footprints

The path to this tool, with its wrong turns. The [whole page](docs/FOOTPRINTS.md) takes five minutes.

| | |
|---|---|
| 🌱 **Curiosity Before Code** | Can I store the parsed JSON and check the signature later? [No. Six of eight signatures break.](docs/experiments.md) |
| 🏺 **The Failure Museum** | Six real defects, from the lucky tab to the purple bar |
| ⚡ **What If Everything Breaks?** | An answer is a promise, also when the server is killed a moment later |
| 💬 **What I Asked, What Changed** | Four requests that changed the project |
| 🏢 **If This Were My Company's Infrastructure** | Five steps before this could be trusted, in order |

## 🧠 Decisions and their price

| Decision | Why | The price |
|---|---|---|
| [Store the raw bytes](docs/adr/0001-store-raw-bytes.md) | a signature covers bytes, not meaning | no search inside bodies |
| [Two secret addresses](docs/adr/0002-two-secret-addresses.md) | the hook URL is given away, reading must not be | a lost reading address is gone |
| [Store, then announce, one at a time](docs/adr/0003-store-then-announce.md) | catching up is always complete | nothing runs in parallel there |
| [One process, one file](docs/adr/0004-one-process-one-file.md) | it starts with one command | no second worker process |
| [Plain JavaScript](docs/adr/0005-plain-javascript.md) | text from strangers stays text | not made for huge lists |

## 🐞 What went wrong on the way

These are real defects that were found and repaired in this project:

| Defect | How it was found | What changed |
|---|---|---|
| The forward command [skipped a request](docs/incident-reports/03-the-forgotten-request.md) after a crash | the first run of the drill | it notes a request as done only after it is done |
| A body of 100 kB [became 90 MB](docs/incident-reports/02-body-that-grew.md) | asking for the worst possible JSON | the formatted view has a limit |
| Closing a tab [caused an error](docs/incident-reports/01-the-lucky-tab.md), sometimes | a red run on GitHub | sending and listening end together |
| A chart painted over the buttons | opening the page in a browser | two parts no longer share a name |
| The secret address was in the server log | asking who else reads the log | it is shortened |

## 🔒 Security

Everything on the page was written by strangers, so it is shown only as text, and the browser is told to run no
other code. Senders cannot read. Signing secrets are never stored. There is no login, so this belongs on one
computer or behind a protected proxy. More: [security notes](SECURITY.md)

## 🏭 What it has to do with real work

| In this project | In a company |
|---|---|
| Compare what was sent with what was signed | support for an integration that "does not work" |
| Repeat one request until the app handles it | reproducing a bug before repairing it |
| Kill the server and count | checking a promise before customers do |
| Incident report with cause and lesson | a review after an outage |
| Upgrade an old database without loss | every software update |

## 🚧 Limits and next steps

The most important limits: no login, one process, and a real service on the internet has not been connected yet.
The [full list](docs/LIMITATIONS.md) also says what real use would need. My next step is
[a real GitHub webhook](docs/guides/github-webhook.md).

<details>
<summary>📁 Folders in this repository</summary>

```
src/webhook_inspector/   the server, the page and the command line
scripts/                 demo webhooks, drill, speed measurement, detective game
experiments/             questions that were tested
tests/                   automatic tests
docs/                    architecture, decisions, incident reports, guides, pictures
```

</details>

<details>
<summary>📖 Sources</summary>

- [7 Coding Projects You Can Start Friday and Finish by Sunday](https://positive-bike-4d9.notion.site/7-Coding-Projects-You-Can-Start-Friday-and-Finish-by-Sunday-434d86ed222e81e2b2a5d24d654f8114), the guide with the idea and the basic version
- [FastAPI: using the request directly](https://fastapi.tiangolo.com/advanced/using-request-directly/) and [WebSockets](https://fastapi.tiangolo.com/advanced/websockets/)
- [GitHub](https://docs.github.com/en/webhooks), [Stripe](https://docs.stripe.com/webhooks) and [Standard Webhooks](https://www.standardwebhooks.com/) on signatures
- [andrej-karpathy-skills](https://github.com/multica-ai/andrej-karpathy-skills), the coding rules in [CLAUDE.md](CLAUDE.md), MIT licensed

</details>

[Changelog](CHANGELOG.md) · [MIT License](LICENSE)

## 🙋 Who made this

I am Rubaiya, a Master's graduate in IT, based in Germany, with a passion for machine learning and IT
infrastructure. I chose the topic, the coding rules and the structure, and I own this repository. Claude, an AI
assistant, designed and wrote the code, the tests and the first version of the documents. What I have
personally run and reviewed is recorded in my [learning journal](docs/LEARNING_JOURNAL.md) and in
[AI assistance](docs/AI_ASSISTANCE.md).
