# 🤝 AI assistance

I say this openly, so that nobody has to guess: an AI assistant, Claude, did most of the building. This page
separates what is mine, what is not, and what I still have to check.

## Who did what

| Part | Me | AI assistance | Tested by | Reviewed by me |
|---|---|---|---|---|
| Topic: a webhook inspector | chose it from a [public guide](https://positive-bike-4d9.notion.site/7-Coding-Projects-You-Can-Start-Friday-and-Finish-by-Sunday-434d86ed222e81e2b2a5d24d654f8114) | | | yes, own choice |
| Going further than the guide | asked for it | Claude chose the additions | | not yet |
| Coding rules in [CLAUDE.md](../CLAUDE.md) | chose them | Claude checked the code against them | | yes, own choice |
| Structure of these documents | asked for the pattern of my [measurement lab](https://github.com/rubak714/measurement-monitoring-lab) | Claude applied it | | yes, own request |
| Rule: say openly who did what | set it | | | yes, own rule |
| Architecture and [decisions](TECHNICAL_DECISIONS.md) | | Claude | drill | not yet |
| Python, JavaScript, Docker and CI | | Claude | automatic tests, drill | not yet |
| Tests, drill, experiments, detective game | | Claude | they run on GitHub | not yet |
| [Incident reports](incident-reports/README.md) | | Claude found, repaired and wrote them | tests for each defect | not yet |
| Documents, diagrams, screenshots | | Claude | links are tested | not yet |
| [Own runs on an own computer](LEARNING_JOURNAL.md) | open | guide by Claude | | not yet |

"Not yet" is not modesty. It changes only when I have really read or run that part.

## What came from the guide

| From the guide | Added on top |
|---|---|
| a unique URL that accepts five methods | two more methods, any path, separate addresses to send and to read |
| method, path, headers, body and time in SQLite | raw bytes, upgrades of old databases, limits, clean-up |
| a page with the newest requests first, everything escaped | overview, filter, sender, retries, files in forms, dark mode |
| live updates over WebSockets (its stretch goal) | catching up after a lost connection |
| | signature check with an explanation, forwarding, custom replies, copy as curl, export |

## What "tested" means here

Automatic tests show that the code does what Claude expected. They do not show that a person understood it.
That is why the two columns are separate.

The texts here are written in my voice. Claude drafted them.
