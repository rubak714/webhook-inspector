"""Is it safe to store the parsed JSON and check the signature later?

    uv run python experiments/raw_bytes.py

Eight harmless JSON bodies are signed, parsed, written again and checked.
"""

import hashlib
import hmac
import json

BODIES = {
    "spaces as Python writes them": '{"id": 1, "ok": true}',
    "no spaces, as JavaScript writes it": '{"id":1,"ok":true}',
    "indented by hand": '{\n  "id": 1\n}',
    "price with two decimals": '{"price": 10.00}',
    "accent sent as é": '{"name": "Zoé"}',
    "accent sent as \\u00e9": '{"name": "Zo\\u00e9"}',
    "large number as 1E5": '{"n": 1E5}',
    "slash sent as \\/": '{"url": "http:\\/\\/x"}',
}


def signature(body: str) -> str:
    return hmac.new(b"secret", body.encode(), hashlib.sha256).hexdigest()


def survives() -> dict[str, bool]:
    """Does the signature still match after parsing and writing the JSON again?"""
    return {
        name: signature(json.dumps(json.loads(body))) == signature(body)
        for name, body in BODIES.items()
    }


if __name__ == "__main__":
    results = survives()
    for name, fits in results.items():
        print(f"{'ok    ' if fits else 'BROKEN'}  {name}")
    print(f"{sum(results.values())} of {len(results)} signatures survive")
