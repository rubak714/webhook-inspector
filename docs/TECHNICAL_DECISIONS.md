# 🧠 Technical decisions

Each larger decision has its own short page with the alternatives and the price.

<table>
<tr><th width="60" align="left">No.</th><th width="390" align="left">Decision</th><th width="390" align="left">The price</th></tr>
<tr><td><a href="adr/0001-store-raw-bytes.md">0001</a></td><td>Store the raw bytes</td><td>no search inside bodies</td></tr>
<tr><td><a href="adr/0002-two-secret-addresses.md">0002</a></td><td>Two secret addresses, one to send and one to read</td><td>a lost reading address is gone</td></tr>
<tr><td><a href="adr/0003-store-then-announce.md">0003</a></td><td>Store and announce one request at a time</td><td>nothing runs in parallel there</td></tr>
<tr><td><a href="adr/0004-one-process-one-file.md">0004</a></td><td>One process and one SQLite file</td><td>no second worker process</td></tr>
<tr><td><a href="adr/0005-plain-javascript.md">0005</a></td><td>Plain JavaScript, and only text on the page</td><td>not made for huge lists</td></tr>
</table>

Smaller ones:

<table>
<tr><th width="280" align="left">Choice</th><th width="560" align="left">Reason</th></tr>
<tr><td>FastAPI</td><td>the guide this project started from uses it, and it includes WebSockets</td></tr>
<tr><td>uv</td><td>one command installs the exact versions from the lock file</td></tr>
<tr><td>No forwarding from the server</td><td>a server that calls any address on request can be used to attack the network behind it. The <code>forward</code> command runs on my own computer instead</td></tr>
<tr><td>Replies only as JSON or plain text</td><td>a reply as HTML would let a stranger place a web page on this address</td></tr>
<tr><td>Limits for the readable view</td><td>a small body can be built to become a huge one, see <a href="incident-reports/02-body-that-grew.md">incident 2</a></td></tr>
</table>

Claude made these decisions while building. Which of them I have reviewed is in
[AI assistance](AI_ASSISTANCE.md).
