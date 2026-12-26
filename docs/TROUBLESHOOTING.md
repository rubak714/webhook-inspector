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

| Check | Typical reason |
|---|---|
| Is it the secret of **this** webhook? | every webhook has its own, also for test and live mode |
| Is it the signing secret, not the API key? | they look alike |
| Is the right provider selected? | the headers show who sent it |
| Was the request changed on the way? | compare the raw body with what the sender shows |

"Signed 3600 seconds away from arrival" means that the signature is right but old. This happens after a
manual replay, or when the clock of a computer is wrong.

## The page

| What I see | What it means |
|---|---|
| "Reconnecting" | the server is away. The page tries again and fetches what it missed |
| "This inspector is gone" | deleted, expired after 7 quiet days, or an incomplete link |
| "Copy failed" | browsers allow copying only on `https` or `localhost` |
| The filter does not find an old request | it searches the loaded ones. "Load older requests" brings more |
| Requests are missing at the bottom | only the newest 500 are kept |

## The forward command

| What it prints | What it means |
|---|---|
| `-> 500` | my app got the request and failed. That is the bug to look for |
| `-> failed: ...` | my app is not running, or the address after `--to` is wrong |
| `Connection lost, reconnecting...` | the inspector is away. Nothing is lost, it catches up |

A request that failed is not sent again by itself. `--id 42` repeats it.
