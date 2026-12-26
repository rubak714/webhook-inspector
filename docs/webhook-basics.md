# 📚 Webhooks in five minutes

## What a webhook is

Normally my program asks a service: "Is there anything new?" With a webhook it is the other way round.
I leave my address with the service, and it calls me when something happens. It is the difference between
walking to the letter box every hour and having a doorbell.

Technically a webhook is one ordinary HTTP request, almost always a `POST` with a JSON body.

## Why they are hard to debug

| Difficulty | What it feels like |
|---|---|
| The other side starts the call | nothing to click, nothing to repeat |
| The sender is a machine | it says "failed", and not why |
| The request is gone afterwards | nobody can look at it again |
| My computer has no public address | the service cannot reach `localhost` |

An inspector answers all four: it has an address, keeps every request, and can repeat it.

## The words that come up

| Word | Meaning |
|---|---|
| Header | a labelled line before the body, such as `Content-Type: application/json` |
| Body | the content itself, as bytes. It does not have to be text |
| Signature | a fingerprint of the body, made with a secret that only the sender and I know |
| HMAC | the usual way to make that fingerprint |
| Retry | the sender got no good answer and delivers the same event again |
| Replay | somebody copies an old, valid request and sends it again |
| Status code | my answer: `2xx` means "received", everything else usually causes a retry |

## Three rules for a receiver

1. **Check the signature on the raw bytes.** Parsing the JSON and writing it again changes them.
   [An experiment](experiments.md#is-parsed-json-good-enough) shows how often.
2. **Expect every event twice.** A retry is normal, so remember the ID of what is already done.
3. **Answer first, work later.** A slow answer looks like a failure and causes another retry.

Official pages: [GitHub](https://docs.github.com/en/webhooks),
[Stripe](https://docs.stripe.com/webhooks),
[Standard Webhooks](https://www.standardwebhooks.com/)
