# 🔬 Experiments

Two questions where an opinion was not enough. Both run in a few seconds, and Claude ran them.

## Is parsed JSON good enough?

**Question.** Can I store the parsed JSON and check the signature later?

```bash
uv run python experiments/raw_bytes.py
```

Eight harmless bodies were signed, parsed, written again with Python and checked:

| Body | Signature afterwards |
|---|---|
| spaces as Python writes them | ok |
| accent sent as `\u00e9` | ok |
| no spaces, as JavaScript writes it | broken |
| indented by hand | broken |
| price with two decimals, `10.00` | broken |
| accent sent as `é` | broken |
| large number as `1E5` | broken |
| slash sent as `\/` | broken |

**Answer.** No. Only 2 of 8 survive. The meaning is the same, but the bytes are not, and the signature only
knows bytes. A [test](../tests/test_experiments.py) keeps this table true.

**What followed.** Bodies are [stored raw](adr/0001-store-raw-bytes.md), and when a signature does not fit, the
inspector tries whether different spacing would explain it.

## Can requests be announced in the wrong order?

**Question.** Is the lock around "store, then announce" needed, or only superstition?

```bash
uv run python experiments/publish_order.py
```

| 1,000 requests at once | Announced after a newer one, without the lock | With the lock |
|---|---|---|
| as it is | 0 | 0 |
| each storing thread held up for 0 to 2 ms | 549 | 0 |

**Answer.** On a quiet computer the wrong order never happened. 20,000 further requests did not show it
either. As soon as threads are held up, which a busy computer does without asking, about half of the requests
were late. The second number changes from run to run, the zeros with the lock do not.

**What followed.** [The lock stays](adr/0003-store-then-announce.md), with an honest reason.
