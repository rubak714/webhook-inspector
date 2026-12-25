# Webhook Inspector

**See exactly what a webhook sent you.** Get a URL, point a service at it, and watch every request
arrive live: method, path, query string, headers and body.

![The inspector showing a test Stripe-style event with its signature verified](docs/screenshot.png)

## 👋 Hi, I am Rubaiya

I am a Master's graduate in IT, based in Germany, with a passion for machine learning and IT
infrastructure. Webhooks are a small but very real piece of infrastructure: one service calls
another, and when the call goes wrong, all you often have is "it didn't work". This tool shows
what was really sent.

> **To be clear from the start:** Claude, an AI assistant, wrote the code, tests and docs in this
> repo. I chose the project and set the direction. Who did what is in
> [How this was built](#%EF%B8%8F-how-this-was-built-honestly).

## 🧰 What it does

- **Captures anything.** GET, POST, PUT, PATCH, DELETE, HEAD and OPTIONS, on the hook URL or any
  path below it. Bodies are stored as raw bytes, so broken JSON and binary uploads are kept too.
- **Updates live** over a WebSocket. After a dropped connection the page reconnects and fetches
  what it missed.
- **Checks signatures** for GitHub, Stripe, Slack, Shopify and
  [Standard Webhooks](https://www.standardwebhooks.com/), and says why one fails. The secret is
  used once and never stored.
- **Forwards to your machine.** One command repeats each request, byte for byte, against
  an app on localhost, or replays a single one.
- **Fakes failures.** Choose the status, body and delay senders get back, to test their retries.
- **Copies as curl**, quoted so that a hostile request cannot run anything in your shell.

## 🚀 Run it

You need [uv](https://docs.astral.sh/uv/getting-started/installation/) and Python 3.11 or newer.

```sh
git clone https://github.com/rubak714/webhook-inspector.git
cd webhook-inspector
uv sync
uv run webhook-inspector serve
```

Open <http://localhost:8000>, create a URL, and send something to it:

```sh
curl -X POST 'http://localhost:8000/h/<your id>/orders' -H 'Content-Type: application/json' -d '{"paid": true}'
```

Services on the internet cannot reach localhost. To receive from them, run the app on a server or
behind a tunnel, and set `WI_PUBLIC_URL` to its public address.

### Forward to a local app

Pass the address of the inspector page (`/b/...`), not the hook URL:

```sh
uv run webhook-inspector forward 'http://localhost:8000/b/<your id>' --to http://localhost:3000/webhooks
```

Add `--id 42` to replay request 42 and exit.

### Settings

| Variable | Default | Meaning |
| --- | --- | --- |
| `WI_DB_PATH` | `webhooks.db` | SQLite file |
| `WI_PUBLIC_URL` | taken from the request | Base of the URLs shown |

Bodies over 1 MB get a 413 and are not stored. Each inspector keeps its newest 500 requests, and is
deleted after 7 days without any.

## 🗺️ How it works

```
sender ── any method ──▶ /h/{hook_id}/...  ──▶ SQLite ──▶ JSON API ──▶ page
                                │                                       ▲
                                └──────── in-memory hub ── WebSocket ───┤
                                                                        └── forward command ──▶ your app
```

Four decisions worth knowing:

- **Two IDs per inspector.** The hook URL only lets people send. Reading needs a separate, unrelated
  ID, so giving a third party the hook URL does not show them what others sent.
- **Everything captured is hostile.** The page only writes it with `textContent`, and a Content
  Security Policy blocks inline scripts as a second defence. Raw bodies are only ever downloads.
- **Nothing is missed on reconnect.** Requests are published in the order of their IDs, so asking
  for "everything after the last ID I saw" is always complete.
- **Limits apply while reading.** A body is refused as soon as it passes the limit, even
  without a `Content-Length`.

## ✅ Tests

```sh
uv run pytest
```

The 59 tests include the signature examples published by GitHub, Slack and Standard Webhooks, shell
injection attempts against the generated curl command, and forwarding between two real servers
with a restart in the middle.

`scripts/bench.py` measures speed. On a 4-core cloud machine shared with the benchmark itself, 20
senders got about 400 to 500 requests per second over three runs of 5,000. All 5,000 were pushed
live each time, with a median delay of 17 to 25 ms and a 95th percentile of 120 to 161 ms.

## 🚧 What it does not do

- Runs as one process, because live updates go through memory. Several workers would need
  something like Redis between them.
- There are no accounts and no rate limiting. Anyone who can open the home page can create an
  inspector, so put it behind a login or a proxy before exposing it publicly.
- The formatted JSON view parses numbers, so `10.00` shows as `10.0`. "Show raw" has the original.
- The server's access log contains inspector page IDs, so treat the log as private too.

## 🛠️ How this was built (honestly)

**Claude wrote the code, the tests and the docs.** I would rather you read that here than guess it.

| Job | 🤖 Claude | 🙋 Me |
|---|:---:|:---:|
| Picked the project, from a public guide of weekend coding projects | | ✅ |
| Asked for it to go further than the guide | | ✅ |
| Chose the coding guidelines it had to follow ([CLAUDE.md](CLAUDE.md)) | | ✅ |
| Asked for this section, so nobody has to wonder | | ✅ |
| Chose the extra features and the design | ✅ | |
| Wrote the code, tests and docs | ✅ | |
| Ran the tests, the browser check and the benchmark | ✅ | |
| Owns this repository | | ✅ |

The longer version, including what came from the guide and what was added, is in
[docs/how-this-was-built.md](docs/how-this-was-built.md).

## 🙏 Thanks

- The idea and the basic version come from the guide
  [7 Coding Projects You Can Start Friday and Finish by Sunday](https://positive-bike-4d9.notion.site/7-Coding-Projects-You-Can-Start-Friday-and-Finish-by-Sunday-434d86ed222e81e2b2a5d24d654f8114).
- The guidelines in `CLAUDE.md` come from
  [andrej-karpathy-skills](https://github.com/multica-ai/andrej-karpathy-skills), MIT licensed.

## 📄 License

[MIT](LICENSE)
