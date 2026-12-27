# Webhook Inspector

**Webhook Inspector catches the messages that other services send to my app, shows them the moment they arrive, and
says what is wrong with them.**

[![CI](https://github.com/rubak714/webhook-inspector/actions/workflows/ci.yml/badge.svg)](https://github.com/rubak714/webhook-inspector/actions/workflows/ci.yml)
![Python 3.11 to 3.13](docs/badges/python.svg)
![Web: FastAPI](docs/badges/fastapi.svg)
![Data: SQLite](docs/badges/sqlite.svg)
![Live: WebSockets](docs/badges/websockets.svg)
![Docker compose](docs/badges/docker.svg)
![Tested on Linux and Windows](docs/badges/systems.svg)
[![License: MIT](docs/badges/license.svg)](LICENSE)

![Overview of an inspector: four numbers, requests per minute, methods and senders](docs/screenshots/overview.png)

> [!IMPORTANT]
> **The senders in the pictures are invented.** A [demo script](scripts/demo.py) plays GitHub, Stripe and Shopify.
> An AI assistant wrote most of this project, and I say [exactly which parts](docs/AI_ASSISTANCE.md).

⏱️ **In a hurry?** Look at the [results](#-results), one [story of a bug](docs/incident-reports/03-the-forgotten-request.md)
and the [detective game](#-play-detective).

## 🌍 The real problem, and who it helps

Somebody pays in an online shop. The payment service now has to tell the shop: "The money is here." It sends a
small message from computer to computer. This message is called a **webhook**.

If the message gets lost or is refused, the customer has paid and nothing happens. Finding the reason is hard. The
sender only says "failed", and the message itself is already gone.

These people have the problem, and this is how the project helps them:

<table>
<tr><th width="280" align="left">Who</th><th width="560" align="left">What gets easier</th></tr>
<tr><td>Developer</td><td>They see the exact message and can send it to their own app again, as often as they need.</td></tr>
<tr><td>Support team</td><td>They can say why a message was refused, and not only that it was refused.</td></tr>
<tr><td>Small company</td><td>The messages stay on its own computer. No other website gets to read them.</td></tr>
</table>

**The business value:** find the reason sooner, repair the right thing, and keep customer data in the house. I have
not measured this in a real company, so I promise no numbers. New to webhooks?
[Webhooks in five minutes](docs/webhook-basics.md)

## 🧒 How I would explain it to a 10-year-old

Imagine you are waiting for a letter from a friend. The friend says: "I sent it!" But you have nothing. Where is
the letter?

My program is a **glass letterbox**. Every letter that comes in stays there, and you can see it right away. You can
see who sent it, when it came, and every word in it. Nothing gets thrown away while you are not looking.

Some letters have a **secret stamp**. Only you and your friend know how to make it. If the stamp is right, nobody has
changed the letter. If the stamp is wrong, my program tells you, and often it can also tell you why.

And if your little brother did not listen, you can read him the **same letter again**. And again. Until he gets it.

In real life, the friend is a shop or a bank, and the little brother is the app I am building.

## 🎨 What it does

I create an address, give it to a service, and watch what comes in:

<table>
<tr><th width="420" align="left">Read it</th><th width="420" align="left">Check it</th></tr>
<tr><td><img src="docs/screenshots/request.png" alt="A repeated Stripe delivery with a valid signature" width="410"><br><b>One message.</b> Who sent it, if it came before, and what is in it.</td><td><img src="docs/screenshots/signature-explained.png" alt="A refused signature with the reason: a space around the secret" width="410"><br><b>A wrong stamp, with the reason.</b> The secret was copied with a space.</td></tr>
<tr><td><img src="docs/screenshots/overview-dark.png" alt="The overview in dark mode" width="410"><br><b>Overview.</b> How many, how often and from whom, also in dark mode.</td><td><img src="docs/screenshots/replies.png" alt="Reply settings with status 503 and a delay of 5 seconds" width="410"><br><b>My own answers.</b> Say "error" on purpose, and watch the sender try again.</td></tr>
</table>

It can also [send every message on](#-forward-to-my-own-app) to the app on my own computer. Claude took these
pictures from the running program on a cloud computer.

## 🧩 How it works

![Block diagram: senders, capture, SQLite, live hub, reader, page, forward command and the five questions about every request](docs/diagrams/how-it-works.svg)

Five parts share the work:

<table>
<tr><th width="280" align="left">Part</th><th width="560" align="left">Its job</th></tr>
<tr><td>Capture</td><td>Takes every message exactly as it was sent, up to 1 MB.</td></tr>
<tr><td>SQLite</td><td>Keeps the newest 500 messages of each inspector in one file.</td></tr>
<tr><td>Live hub</td><td>Tells the open pages about new messages, in the right order.</td></tr>
<tr><td>Page</td><td>Shows the list, the overview, the content and the signature check.</td></tr>
<tr><td><code>forward</code> command</td><td>Repeats each message, byte for byte, for an app on my computer.</td></tr>
</table>

And this is the way from a new message to a repaired app:

![Workflow: arrive, store, announce, read, check, forward, fix, and forward again](docs/diagrams/workflow.svg)

More: [architecture](docs/ARCHITECTURE.md) and [five decisions, with their price](docs/TECHNICAL_DECISIONS.md)

## 📊 Results

A script called the [drill](scripts/drill.py) attacks the program and counts what is left. It writes these numbers
itself, nobody types them:

<!-- drill:start -->
<table>
<tr><th width="280" align="left">Test</th><th width="560" align="left">Result</th></tr>
<tr><td>Server killed under load: answered requests</td><td>202 of 202 still there</td></tr>
<tr><td>Server killed while forwarding: requests forwarded</td><td>60 of 60, 60 deliveries</td></tr>
<tr><td>50 stalled senders: answer to everybody else</td><td>1 ms (median)</td></tr>
<tr><td>Hostile bodies stored and shown</td><td>14 of 14, slowest view 0.12 s</td></tr>
<tr><td>Bodies at and one byte over the limit</td><td>answers 200 and 413</td></tr>
<tr><td>Signature verdicts, right and wrong ones</td><td>22 of 22 correct</td></tr>
</table>
<!-- drill:end -->

The most important line is the first one. An answer is a promise: every message that got an answer was still there
after the crash.

**The limits of these numbers:** they come from one cloud computer. In a separate run it handled 524 to 584 messages
per second. Another computer gives other numbers. What each line means: [results](docs/results.md)

### 🐞 What went wrong on the way

These were real mistakes in this project, and all of them are repaired:

<table>
<tr><th width="180" align="left">What happened</th><th width="330" align="left">How it was found</th><th width="330" align="left">What changed</th></tr>
<tr><td>The forward command <a href="docs/incident-reports/03-the-forgotten-request.md">skipped a message</a> after a crash</td><td>the first run of the drill</td><td>It ticks a message off only after it is done.</td></tr>
<tr><td>A small message <a href="docs/incident-reports/02-body-that-grew.md">grew to 90 MB</a> on the page</td><td>asking for the worst possible message</td><td>The readable view has a limit.</td></tr>
<tr><td>Closing a tab <a href="docs/incident-reports/01-the-lucky-tab.md">caused an error</a>, sometimes</td><td>a red test on GitHub</td><td>Sending and listening now end together.</td></tr>
<tr><td>A chart lay on top of the buttons</td><td>opening the page in a browser</td><td>A test now clicks these buttons in a real browser.</td></tr>
</table>

## 🛠️ Tools I used, and why

Each tool has one clear job:

<table>
<tr><th width="280" align="left">Tool</th><th width="560" align="left">Why this one</th></tr>
<tr><td>Python and FastAPI</td><td>They receive the messages. FastAPI also has WebSockets built in.</td></tr>
<tr><td>SQLite</td><td>All data is in one file, and there is no database server to install.</td></tr>
<tr><td>WebSockets</td><td>The page hears about a new message at once and does not have to ask again and again.</td></tr>
<tr><td>Plain JavaScript</td><td>The page is small, so it needs no framework and no build step.</td></tr>
<tr><td>Playwright</td><td>It opens the page in a real browser and clicks, like a person would.</td></tr>
<tr><td>Docker</td><td>The program starts with one command, also without Python.</td></tr>
<tr><td>pytest and GitHub Actions</td><td>Every change is tested on Linux and Windows.</td></tr>
</table>

## 🚀 Try it yourself

You need [uv](https://docs.astral.sh/uv/getting-started/installation/). It also brings Python.

```bash
git clone https://github.com/rubak714/webhook-inspector
cd webhook-inspector
uv sync
uv run webhook-inspector serve
```

Open <http://localhost:8000> and create a URL. Then send twelve invented messages to it:

```bash
uv run python scripts/demo.py HOOK_URL
```

Their signing secret is `demo-secret`. With Docker, start it with `docker compose up --build`.
Something does not work? [Troubleshooting](docs/TROUBLESHOOTING.md) and [Windows](docs/guides/windows.md)

### 🔁 Forward to my own app

```bash
uv run webhook-inspector forward PAGE_URL --to http://localhost:3000/webhooks
```

`PAGE_URL` is the secret address of the page (`/b/...`), not the hook URL. With `--id 42` it repeats only message 42.
If the inspector is away for a while, the command waits, catches up, and leaves nothing out.

### 🔍 Play detective

"Your endpoint refuses our webhook. Can you have a look?" There are seven clues and six suspects. Be careful:
sometimes nothing is wrong.

```bash
uv run python scripts/mystery.py
```

<details>
<summary>⚙️ Settings and tests</summary>

These settings are read from the environment:

<table>
<tr><th width="280" align="left">Setting</th><th width="560" align="left">What it does</th></tr>
<tr><td><code>WI_DB_PATH</code></td><td>The SQLite file. Without it: <code>webhooks.db</code></td></tr>
<tr><td><code>WI_PUBLIC_URL</code></td><td>The address shown on the page, for example behind a tunnel.</td></tr>
<tr><td><code>WI_PASSWORD</code></td><td>Asks for this password before somebody can create an inspector. Without it, everybody can.</td></tr>
</table>

An inspector is deleted after 7 days without a message. These commands run the tests:

```bash
uv run pytest                                   # the tests without a browser
uv run python scripts/drill.py                  # crashes, stalled senders, hostile messages

uv sync --group browser                         # the page in a real browser
uv run playwright install chromium
uv run --group browser pytest tests/test_browser.py
```

What was tested, and what was not: [test results](docs/TEST_RESULTS.md)

</details>

## 🌱 What I learned, and my proof

This part has to come from me. It stays open until I have really done it:

<table>
<tr><th width="280" align="left">My part</th><th width="560" align="left">Status</th></tr>
<tr><td>Run it on my own computer, with a screenshot</td><td><a href="docs/LEARNING_JOURNAL.md#milestones">milestones 1 to 3</a>: open</td></tr>
<tr><td>Receive a real webhook from GitHub</td><td><a href="docs/guides/github-webhook.md">the guide is ready</a>: open</td></tr>
<tr><td>Add a ninth sender, with my own test</td><td><a href="docs/LEARNING_JOURNAL.md#milestones">milestone 8</a>: open</td></tr>
<tr><td>Four questions in my own words</td><td><a href="docs/LEARNING_JOURNAL.md#questions-i-want-to-answer-in-my-own-words">the questions are ready</a>: open</td></tr>
</table>

The wrong turns and small discoveries of this project are in [my Engineering Footprints](docs/FOOTPRINTS.md).

## 🚧 What is left

- **My parts** in the table above. They come first.
- **Real use:** no real service on the internet has been connected yet.
- **Login:** there is one shared password and no accounts, so this is a tool for one person or a small team.
- **Size:** it runs as one process on one computer.
- **Security:** messages come from strangers, so the page shows them only as text. The file is not encrypted.
  More: [security notes](SECURITY.md)

All known limits, and what real use would need: [limits](docs/LIMITATIONS.md)

<details>
<summary>📖 Sources</summary>

- [7 Coding Projects You Can Start Friday and Finish by Sunday](https://positive-bike-4d9.notion.site/7-Coding-Projects-You-Can-Start-Friday-and-Finish-by-Sunday-434d86ed222e81e2b2a5d24d654f8114), the guide with the idea and the basic version
- [FastAPI: using the request directly](https://fastapi.tiangolo.com/advanced/using-request-directly/) and [WebSockets](https://fastapi.tiangolo.com/advanced/websockets/)
- [GitHub](https://docs.github.com/en/webhooks), [Stripe](https://docs.stripe.com/webhooks) and [Standard Webhooks](https://www.standardwebhooks.com/) on signatures
- [andrej-karpathy-skills](https://github.com/multica-ai/andrej-karpathy-skills), the coding rules in [CLAUDE.md](CLAUDE.md), MIT licensed

</details>

[Changelog](CHANGELOG.md) · [MIT License](LICENSE)

## 🙋 Who did what

I am Rubaiya, a Master's graduate in IT, based in Germany, with a passion for machine learning and IT
infrastructure. I own this repository.

<table>
<tr><th width="280" align="left">Who</th><th width="560" align="left">What</th></tr>
<tr><td>Rubaiya</td><td>Chose the topic, the coding rules and the structure. Does the open parts above.</td></tr>
<tr><td>Claude, an AI assistant</td><td>Designed and wrote the code, the tests, the pictures and the first version of the documents.</td></tr>
</table>

Thank you, Claude. The full list, with what I have reviewed so far: [AI assistance](docs/AI_ASSISTANCE.md)
