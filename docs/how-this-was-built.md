# How this was built (the honest version)

I would rather you hear this from me than guess it.

## Who did what

**Claude, an AI assistant by Anthropic, wrote the code, the tests and the documentation**, and ran
the tests, the browser check and the benchmark in a cloud environment. The benchmark numbers in the
README come from there, not from my own computer.

**What I did:**

- **Chose the project.** I picked it from a public guide of weekend coding projects.
- **Set the direction.** I asked for a more advanced version than the guide describes, and for the
  code to follow the guidelines in [CLAUDE.md](../CLAUDE.md).
- **Set the honesty rule.** I asked for an open record of who contributed what.
- **Own the repository.**

## What came from the guide, and what was added

| From the guide | Added on top, chosen by Claude |
|---|---|
| A unique URL that accepts GET, POST, PUT, PATCH and DELETE | HEAD and OPTIONS, and any path below the URL |
| Method, path, headers, body and time saved in SQLite | Raw bytes for download, a size limit, automatic clean-up |
| A page with the newest requests first, everything escaped | Separate send and read links, a Content Security Policy |
| Live updates over WebSockets (its stretch goal) | Catching up on missed requests after a reconnect |
| | Signature checks for five providers |
| | Forwarding to a local app, custom replies, copy as curl |

## What I have not done yet

I will tick these when they are true, and not before.

- [ ] Run it on my own computer and add my own screenshots and benchmark numbers
- [ ] Point a real service at it, such as a GitHub webhook
- [ ] Explain every file without notes
- [ ] Add a feature written and committed by me
