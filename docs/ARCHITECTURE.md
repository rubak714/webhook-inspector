# 🗺️ Architecture

![Block diagram: senders, the capture route, SQLite, the live hub, the reader, the page and the forward command](diagrams/how-it-works.svg)

## The files

<table>
<tr><th width="280" align="left">File</th><th width="560" align="left">Job</th></tr>
<tr><td><a href="../src/webhook_inspector/app.py"><code>app.py</code></a></td><td>the capture route, the JSON API, the WebSocket, the pages</td></tr>
<tr><td><a href="../src/webhook_inspector/store.py"><code>store.py</code></a></td><td>SQLite: tables, upgrades, limits</td></tr>
<tr><td><a href="../src/webhook_inspector/hub.py"><code>hub.py</code></a></td><td>passes new requests to every open page</td></tr>
<tr><td><a href="../src/webhook_inspector/bodies.py"><code>bodies.py</code></a></td><td>turns bytes into something readable</td></tr>
<tr><td><a href="../src/webhook_inspector/signatures.py"><code>signatures.py</code></a></td><td>checks five kinds of signatures and explains a mismatch</td></tr>
<tr><td><a href="../src/webhook_inspector/services.py"><code>services.py</code></a></td><td>recognises the sender and repeated deliveries</td></tr>
<tr><td><a href="../src/webhook_inspector/overview.py"><code>overview.py</code></a></td><td>the numbers of the overview</td></tr>
<tr><td><a href="../src/webhook_inspector/curl.py"><code>curl.py</code></a></td><td>writes a curl command that is safe to paste</td></tr>
<tr><td><a href="../src/webhook_inspector/cli.py"><code>cli.py</code></a></td><td><code>serve</code>, <code>new</code> and <code>forward</code></td></tr>
<tr><td><a href="../src/webhook_inspector/static"><code>static/</code></a></td><td>the page: HTML, CSS and JavaScript without a build step</td></tr>
</table>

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

<table>
<tr><th width="280" align="left">Address</th><th width="560" align="left">Who uses it</th></tr>
<tr><td><code>/h/{hook_id}</code> and everything below</td><td>senders</td></tr>
<tr><td><code>/b/{view_id}</code></td><td>the page</td></tr>
<tr><td><code>/ws/{view_id}</code></td><td>live updates</td></tr>
<tr><td><code>/api/bins/{view_id}/...</code></td><td>the page and the forward command</td></tr>
<tr><td><code>/docs</code></td><td>a description of the API, written by FastAPI</td></tr>
</table>
