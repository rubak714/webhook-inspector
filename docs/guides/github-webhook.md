# 🐙 Connect a real GitHub webhook

The steps to see a real webhook. They follow GitHub's documentation, but nobody has run this page from
beginning to end yet. My own attempt will be in the [learning journal](../LEARNING_JOURNAL.md).

## 1. Start the inspector and give it a public address

GitHub cannot reach `localhost`, so a tunnel is needed. This example uses
[Cloudflare's quick tunnel](https://developers.cloudflare.com/tunnel/get-started/quick-tunnels/),
which needs no account:

```bash
cloudflared tunnel --url http://localhost:8000
```

It prints an address such as `https://some-words.trycloudflare.com`. In a second terminal:

```bash
WI_PASSWORD=choose-one WI_PUBLIC_URL=https://some-words.trycloudflare.com uv run webhook-inspector serve
```

In PowerShell, set both variables first, for example `$env:WI_PASSWORD = "choose-one"`.

> [!WARNING]
> While the tunnel is open, the whole internet can reach the inspector. The password stops strangers from
> creating inspectors. The browser asks for it, and the user name can be anything. Close the tunnel afterwards.

## 2. Create the webhook on GitHub

In a repository of mine: **Settings**, **Webhooks**, **Add webhook**.

<table>
<tr><th width="280" align="left">Field</th><th width="560" align="left">Value</th></tr>
<tr><td>Payload URL</td><td>the hook URL from the page</td></tr>
<tr><td>Content type</td><td><code>application/json</code></td></tr>
<tr><td>Secret</td><td>any long random text, only for this test</td></tr>
<tr><td>Events</td><td>just the push event</td></tr>
</table>

GitHub sends a `ping` immediately. It should appear on the page as **GitHub: ping**.

## 3. Look at it

1. Choose the request, enter the secret, press **Check**. It should say "Valid".
2. On GitHub, open **Recent Deliveries** and press **Redeliver**. The page should show **delivery 2**.
3. In **Replies**, set the status to 503 and redeliver again. GitHub should mark the delivery as failed.

## 4. Clean up

Delete the webhook on GitHub, stop the tunnel, delete the inspector.
