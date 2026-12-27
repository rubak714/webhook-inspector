# 🧯 Troubleshooting

## The webhook does not arrive

```mermaid
flowchart TD
  A[Nothing appears on the page] --> B{Does curl to the hook URL work?}
  B -- "connection refused" --> B1[The inspector is not running]
  B -- "404" --> B2[Wrong address, or the inspector was deleted or expired]
  B -- "413" --> B3[The body is larger than 1 MB]
  B -- "yes, it appears" --> C{Is the sender on the internet?}
  C -- yes --> C1[It cannot reach localhost. Use a tunnel]
  C -- no --> D{Does the sender show an error?}
  D -- "certificate" --> D1[The address needs https]
  D -- "timeout" --> D2[Look at the delay in the reply settings]
  D -- "nothing" --> D3[It has not sent anything. Trigger the event again]
  classDef ask fill:#DBEAFE,stroke:#1D4ED8,color:#111827
  classDef found fill:#FEF3C7,stroke:#B45309,color:#111827
  class A,B,C,D ask
  class B1,B2,B3,C1,D1,D2,D3 found
```

## The signature is not valid

The page tries the usual mistakes itself and names the one that fits. If it says only that nothing matches:

<table>
<tr><th width="280" align="left">Check</th><th width="560" align="left">Typical reason</th></tr>
<tr><td>Is it the secret of <b>this</b> webhook?</td><td>every webhook has its own, also for test and live mode</td></tr>
<tr><td>Is it the signing secret, not the API key?</td><td>they look alike</td></tr>
<tr><td>Is the right provider selected?</td><td>the headers show who sent it</td></tr>
<tr><td>Was the request changed on the way?</td><td>compare the raw body with what the sender shows</td></tr>
</table>

"Signed 3600 seconds away from arrival" means that the signature is right but old. This happens after a
manual replay, or when the clock of a computer is wrong.

## The page

<table>
<tr><th width="280" align="left">What I see</th><th width="560" align="left">What it means</th></tr>
<tr><td>"Reconnecting"</td><td>the server is away. The page tries again and fetches what it missed</td></tr>
<tr><td>"This inspector is gone"</td><td>deleted, expired after 7 quiet days, or an incomplete link</td></tr>
<tr><td>"Copy failed"</td><td>browsers allow copying only on <code>https</code> or <code>localhost</code></td></tr>
<tr><td>The filter does not find an old request</td><td>it searches the loaded ones. "Load older requests" brings more</td></tr>
<tr><td>Requests are missing at the bottom</td><td>only the newest 500 are kept</td></tr>
</table>

## The forward command

<table>
<tr><th width="280" align="left">What it prints</th><th width="560" align="left">What it means</th></tr>
<tr><td><code>-&gt; 500</code></td><td>my app got the request and failed. That is the bug to look for</td></tr>
<tr><td><code>-&gt; failed: ...</code></td><td>my app is not running, or the address after <code>--to</code> is wrong</td></tr>
<tr><td><code>Connection lost, reconnecting...</code></td><td>the inspector is away. Nothing is lost, it catches up</td></tr>
</table>

A request that failed is not sent again by itself. `--id 42` repeats it.
