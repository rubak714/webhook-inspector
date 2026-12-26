# 🚧 Known limits

| Limit | What it means | What real use would need |
|---|---|---|
| No login and no rate limit | whoever reaches the home page can create inspectors and fill the disk | a login or a proxy in front |
| One process | several workers would not hear about each other's requests | a message service such as Redis |
| A power cut | the last moments before it can be lost. A killed process loses nothing, that is tested | `PRAGMA synchronous = FULL`, and it gets slower |
| Bodies above 1 MB | refused with 413 and not stored, not even in part | a higher `max_body_bytes` in `config.py` |
| Only the newest 500 requests | a flood from a stranger pushes the interesting ones out | one inspector for each sender |
| Recognised senders | the headers can be faked. Only a valid signature is a proof | |
| Retries | recognised for senders that repeat an ID in a known place | more entries in `services.py` |
| Signatures | five kinds. Twilio and Discord are recognised, but not checked | their methods, one is not an HMAC at all |
| Forwarding | a failed request is not repeated by itself | a queue with waiting times |
| Data at rest | requests are not encrypted in the file | an encrypted disk, and no real customer data |

**Not tried yet:** a real service on the internet, macOS, several weeks without a restart, and more than a few
open pages at the same time.
