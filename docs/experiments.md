# 🔬 Experiments

Two questions where an opinion was not enough. Both run in a few seconds, and Claude ran them.

## Is parsed JSON good enough?

**Question.** Can I store the parsed JSON and check the signature later?

```bash
uv run python experiments/raw_bytes.py
```

Eight harmless bodies were signed, parsed, written again with Python and checked:

<table>
<tr><th width="280" align="left">Body</th><th width="560" align="left">Signature afterwards</th></tr>
<tr><td>spaces as Python writes them</td><td>ok</td></tr>
<tr><td>accent sent as <code>\u00e9</code></td><td>ok</td></tr>
<tr><td>no spaces, as JavaScript writes it</td><td>broken</td></tr>
<tr><td>indented by hand</td><td>broken</td></tr>
<tr><td>price with two decimals, <code>10.00</code></td><td>broken</td></tr>
<tr><td>accent sent as <code>é</code></td><td>broken</td></tr>
<tr><td>large number as <code>1E5</code></td><td>broken</td></tr>
<tr><td>slash sent as <code>\/</code></td><td>broken</td></tr>
</table>

**Answer.** No. Only 2 of 8 survive. The meaning is the same, but the bytes are not, and the signature only
knows bytes. A [test](../tests/test_experiments.py) keeps this table true.

**What followed.** Bodies are [stored raw](adr/0001-store-raw-bytes.md), and when a signature does not fit, the
inspector tries whether different spacing would explain it.

## Can requests be announced in the wrong order?

**Question.** Is the lock around "store, then announce" needed, or only superstition?

```bash
uv run python experiments/publish_order.py
```

<table>
<tr><th width="180" align="left">1,000 requests at once</th><th width="330" align="left">Announced after a newer one, without the lock</th><th width="330" align="left">With the lock</th></tr>
<tr><td>as it is</td><td>0</td><td>0</td></tr>
<tr><td>each storing thread held up for 0 to 2 ms</td><td>549</td><td>0</td></tr>
</table>

**Answer.** On a quiet computer the wrong order never happened. 20,000 further requests did not show it
either. As soon as threads are held up, which a busy computer does without asking, about half of the requests
were late. The second number changes from run to run, the zeros with the lock do not.

**What followed.** [The lock stays](adr/0003-store-then-announce.md), with an honest reason.
