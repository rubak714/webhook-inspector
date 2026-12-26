# 0001: Store the raw bytes

**Situation.** Most webhooks are JSON, so it is tempting to parse the body and store the result.

**Decision.** The body is stored exactly as it arrived. Parsing happens only for the view.

**Why.** A signature covers the bytes. In [the experiment](../experiments.md#is-parsed-json-good-enough), only
2 of 8 harmless bodies still had a valid signature after they had been parsed and written again. Broken
JSON is also worth keeping, because it may be the very reason for looking.

**Alternatives.** Store parsed JSON: smaller queries, but signatures break. Store both: two versions of the
truth.

**Price.** SQLite cannot search inside the bodies, and every view parses again.
