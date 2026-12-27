# 📚 Webhooks in five minutes

## What a webhook is

Normally my program asks a service: "Is there anything new?" With a webhook it is the other way round.
I leave my address with the service, and it calls me when something happens. It is the difference between
walking to the letter box every hour and having a doorbell.

Technically a webhook is one ordinary HTTP request, almost always a `POST` with a JSON body.

## Why they are hard to debug

<table>
<tr><th width="280" align="left">Difficulty</th><th width="560" align="left">What it feels like</th></tr>
<tr><td>The other side starts the call</td><td>nothing to click, nothing to repeat</td></tr>
<tr><td>The sender is a machine</td><td>it says "failed", and not why</td></tr>
<tr><td>The request is gone afterwards</td><td>nobody can look at it again</td></tr>
<tr><td>My computer has no public address</td><td>the service cannot reach <code>localhost</code></td></tr>
</table>

An inspector answers all four: it has an address, keeps every request, and can repeat it.

## The words that come up

<table>
<tr><th width="280" align="left">Word</th><th width="560" align="left">Meaning</th></tr>
<tr><td>Header</td><td>a labelled line before the body, such as <code>Content-Type: application/json</code></td></tr>
<tr><td>Body</td><td>the content itself, as bytes. It does not have to be text</td></tr>
<tr><td>Signature</td><td>a fingerprint of the body, made with a secret that only the sender and I know</td></tr>
<tr><td>HMAC</td><td>the usual way to make that fingerprint</td></tr>
<tr><td>Retry</td><td>the sender got no good answer and delivers the same event again</td></tr>
<tr><td>Replay</td><td>somebody copies an old, valid request and sends it again</td></tr>
<tr><td>Status code</td><td>my answer: <code>2xx</code> means "received", everything else usually causes a retry</td></tr>
</table>

## Three rules for a receiver

1. **Check the signature on the raw bytes.** Parsing the JSON and writing it again changes them.
   [An experiment](experiments.md#is-parsed-json-good-enough) shows how often.
2. **Expect every event twice.** A retry is normal, so remember the ID of what is already done.
3. **Answer first, work later.** A slow answer looks like a failure and causes another retry.

Official pages: [GitHub](https://docs.github.com/en/webhooks),
[Stripe](https://docs.stripe.com/webhooks),
[Standard Webhooks](https://www.standardwebhooks.com/)
