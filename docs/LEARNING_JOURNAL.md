# 📓 Learning journal

This page is for my own runs, my own screenshots and my own words. An entry gets a date only after I have done
it on my own computer. No AI assistant may fill in an entry.

## Milestones

| | Milestone | How | Date | What really happened |
|---|---|---|---|---|
| 1 | Started the inspector and created a URL | [Start it](../README.md#-try-it-yourself) | not done yet | |
| 2 | Sent the twelve demo webhooks and read the overview | `uv run python scripts/demo.py HOOK_URL` | not done yet | |
| 3 | Checked a signature, right and with a wrong secret | the secret is `demo-secret` | not done yet | |
| 4 | Received a real webhook from GitHub | [guide](guides/github-webhook.md) | not done yet | |
| 5 | Forwarded a request to an app of my own | [Forward](../README.md#-forward-to-my-own-app) | not done yet | |
| 6 | Ran the drill and compared my numbers | `uv run python scripts/drill.py` | not done yet | |
| 7 | Solved three cases of the detective game | `uv run python scripts/mystery.py` | not done yet | |
| 8 | Added a ninth sender to `services.py` with a test | [services.py](../src/webhook_inspector/services.py) | not done yet | |

## How I add a proof

1. Save the screenshot in `docs/my-runs/`, with the milestone in its name, for example `03-signature.png`.
2. Write the date and one honest sentence into the table, also if something went wrong.
3. Link the picture in that sentence and commit it myself.

Before I upload a picture, I check that it shows no real secret, no private address and no name of my computer.

## Questions I want to answer in my own words

- Why must a signature be checked on the raw bytes?
- What is the difference between a retry and a replay?
- Why does the page start to listen before it asks for the past?
- Which of the [decisions](TECHNICAL_DECISIONS.md) would I make differently?
