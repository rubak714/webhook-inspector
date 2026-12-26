# 🧠 Technical decisions

Each larger decision has its own short page with the alternatives and the price.

| | Decision | The price |
|---|---|---|
| [0001](adr/0001-store-raw-bytes.md) | Store the raw bytes | no search inside bodies |
| [0002](adr/0002-two-secret-addresses.md) | Two secret addresses, one to send and one to read | a lost reading address is gone |
| [0003](adr/0003-store-then-announce.md) | Store and announce one request at a time | nothing runs in parallel there |
| [0004](adr/0004-one-process-one-file.md) | One process and one SQLite file | no second worker process |
| [0005](adr/0005-plain-javascript.md) | Plain JavaScript, and only text on the page | not made for huge lists |

Smaller ones:

| Choice | Reason |
|---|---|
| FastAPI | the guide this project started from uses it, and it includes WebSockets |
| uv | one command installs the exact versions from the lock file |
| No forwarding from the server | a server that calls any address on request can be used to attack the network behind it. The `forward` command runs on my own computer instead |
| Replies only as JSON or plain text | a reply as HTML would let a stranger place a web page on this address |
| Limits for the readable view | a small body can be built to become a huge one, see [incident 2](incident-reports/02-body-that-grew.md) |

Claude made these decisions while building. Which of them I have reviewed is in
[AI assistance](AI_ASSISTANCE.md).
