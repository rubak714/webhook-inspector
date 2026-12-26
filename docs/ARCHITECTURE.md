# 🗺️ Architecture

![Block diagram: senders, the capture route, SQLite, the live hub, the reader, the page and the forward command](diagrams/how-it-works.svg)

## The files

| File | Job |
|---|---|
| [`app.py`](../src/webhook_inspector/app.py) | the capture route, the JSON API, the WebSocket, the pages |
| [`store.py`](../src/webhook_inspector/store.py) | SQLite: tables, upgrades, limits |
| [`hub.py`](../src/webhook_inspector/hub.py) | passes new requests to every open page |
| [`bodies.py`](../src/webhook_inspector/bodies.py) | turns bytes into something readable |
| [`signatures.py`](../src/webhook_inspector/signatures.py) | checks five kinds of signatures and explains a mismatch |
| [`services.py`](../src/webhook_inspector/services.py) | recognises the sender and repeated deliveries |
| [`overview.py`](../src/webhook_inspector/overview.py) | the numbers of the overview |
| [`curl.py`](../src/webhook_inspector/curl.py) | writes a curl command that is safe to paste |
| [`cli.py`](../src/webhook_inspector/cli.py) | `serve`, `new` and `forward` |
| [`static/`](../src/webhook_inspector/static) | the page: HTML, CSS and JavaScript without a build step |

## A request arrives

```mermaid
sequenceDiagram
  participant S as Sender
  participant A as Capture route
  participant D as SQLite
  participant H as Live hub
  participant P as Page
  S->>A: POST /h/hook-id/orders
  A->>A: read raw bytes, stop above 1 MB
  rect rgb(219, 234, 254)
  Note over A,H: one at a time
  A->>D: store, count retries, drop number 501
  D-->>A: request 42
  A->>H: announce 42
  end
  H-->>P: 42 is new
  A-->>S: the reply I have chosen
  P->>D: show me 42
```

The answer goes out only after the request is stored. So whatever the sender believes to be delivered is
really there. The [drill](results.md) kills the server to test this.

## The connection drops

```mermaid
sequenceDiagram
  participant P as Page or forward command
  participant A as Inspector
  P--xA: connection lost at request 42
  Note over A: 43 and 44 arrive
  P->>A: connect again
  A-->>P: ready, from now on I tell you everything
  P->>A: what came after 42?
  A-->>P: 43, 44
  A-->>P: 45 is new
```

The order matters. The page first starts to listen and then asks for the past, so nothing can slip
through between the two steps. What arrives twice has the same number and is shown once.

## The data

```mermaid
erDiagram
  BINS ||--o{ REQUESTS : receives
  BINS {
    text hook_id "for senders"
    text view_id "for me, secret"
    real last_used_at "deleted after 7 quiet days"
    int response_status "the reply"
    real response_delay
  }
  REQUESTS {
    int id "never used twice"
    text method
    text path "exactly as sent"
    text headers "order and duplicates kept"
    blob body "raw bytes"
    text delivery_id "the ID of the sender"
    int attempt "2 or more is a retry"
  }
```

## Addresses

| Address | Who uses it |
|---|---|
| `/h/{hook_id}` and everything below | senders |
| `/b/{view_id}` | the page |
| `/ws/{view_id}` | live updates |
| `/api/bins/{view_id}/...` | the page and the forward command |
| `/docs` | a description of the API, written by FastAPI |
