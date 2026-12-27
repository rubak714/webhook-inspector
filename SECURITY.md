# 🔒 Security

Everything in a webhook was written by somebody else. This is how the inspector deals with that:

| Danger | Protection | Checked by |
|---|---|---|
| Code in a header, path or body runs in my browser | only `textContent`, and a Content Security Policy without inline scripts | [test_page.py](tests/test_page.py), [test_security.py](tests/test_security.py) |
| A captured HTML page is opened on this address | bodies can only be downloaded, never displayed as a page | test_security.py |
| The copied curl command runs something in my shell | every value is quoted, control characters are encoded, `@file` is never read | test_security.py, with a real Bash |
| Somebody with the hook URL reads the requests of others | reading needs a second, unrelated ID | test_security.py |
| Strangers create inspectors on a public address | a password, if `WI_PASSWORD` is set | test_security.py |
| The secret ID appears in the server log | it is shortened there | [test_cli.py](tests/test_cli.py) |
| A small body becomes huge while it is prepared for reading | limits for formatting, unpacking and form fields | [test_bodies.py](tests/test_bodies.py), drill |
| Guessing a signature by measuring time | comparison in constant time | `hmac.compare_digest` |
| The server is used to attack other addresses | it never calls an address. Forwarding runs on my computer | |

Signing secrets are used once for the check and never stored. There are no passwords in this repository. The
secrets in the tests and in `scripts/` are invented or come from public documentation.

**What is missing:** user accounts, a rate limit and encryption of the file. So it belongs on my own computer or
behind a protected proxy. More in [known limits](docs/LIMITATIONS.md).

**Found something?** Please open an issue. If it should not be public, use "Report a vulnerability" in the
Security tab, if it is available there.
