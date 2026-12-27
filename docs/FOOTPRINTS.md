# 👣 Rubaiya's Engineering Footprints

A finished project shows the answer. This page shows the way there: the questions, the wrong turns and the
things that broke. Every claim links to a test, a report or an experiment.

> [!NOTE]
> Where it says "I asked", it was my request. Claude, an AI assistant, ran the experiments and wrote this page
> from the records of the project. My own runs are in the [learning journal](LEARNING_JOURNAL.md).

| | |
|---|---|
| 🌱 [Curiosity Before Code](#-curiosity-before-code) | 🏺 [The Failure Museum](#-the-failure-museum) |
| 🔍 [My Inner Detective](#-my-inner-detective) | ⚡ [What If Everything Breaks?](#-what-if-everything-breaks) |
| 💬 [What I Asked, What Changed](#-what-i-asked-what-changed) | 🏢 [If This Were My Company's Infrastructure](#-if-this-were-my-companys-infrastructure) |
| 🎒 [Things Worth Knowing Before Starting](#-things-worth-knowing-before-starting) | |

## 🌱 Curiosity Before Code

| Question | Tempting answer | What the test said |
|---|---|---|
| Can I store the parsed JSON and check the signature later? | of course, it is the same data | [no, 6 of 8 signatures break](experiments.md#is-parsed-json-good-enough) |
| Is the lock around "store, then announce" needed? | surely | [never on a quiet computer, very much on a busy one](experiments.md#can-requests-be-announced-in-the-wrong-order) |
| Is a body of 1 MB harmless? | yes, there is a limit | [no, it could grow 900 times](incident-reports/02-body-that-grew.md) |
| Does a restart lose requests? | the test says no | [the test was too polite](incident-reports/03-the-forgotten-request.md) |

## 🏺 The Failure Museum

Real defects of this project. Nothing here was staged.

| Exhibit | What it looked like | What it really was | Found by |
|---|---|---|---|
| 🎲 **The lucky tab** | a green test | it failed in 30 of 48 repetitions | the first run on GitHub |
| 🎈 **The balloon** | a small JSON body | 90 MB of spaces | asking for the worst case |
| 📮 **The skipped letter** | a green test with a restart | noted as done before it was done | killing the server |
| 💶 **The rounded price** | `10.0` | the sender wrote `10.00` | reading the code |
| 🟪 **The purple bar** | a new chart | two parts of the page shared the name `bar`, and the chart painted over the buttons | opening the page in a browser |
| 🐧 **The wrong Bash** | seven red tests on Windows | `bash` there starts another system than Git Bash | running the tests on Windows |

The full stories: [incident reports](incident-reports/README.md)

## 🔍 My Inner Detective

"Your endpoint refuses our webhook." Where do I begin?

```mermaid
flowchart TD
  A[The signature is refused] --> B{Is there a signature header?}
  B -- no --> B1[lost on the way, or never sent]
  B -- yes --> C{Is my secret exactly the same?}
  C -- "other words" --> C1[secret of another webhook]
  C -- "a space more" --> C2[copied with a space]
  C -- yes --> D{Are the bytes the same?}
  D -- no --> D1[somebody rewrote the body]
  D -- yes --> E{Is it recent?}
  E -- no --> E1[old delivery or replay]
  E -- yes --> F[valid, and that is a result too]
  classDef ask fill:#DBEAFE,stroke:#1D4ED8,color:#111827
  classDef bad fill:#FEE2E2,stroke:#B91C1C,color:#111827
  classDef good fill:#DCFCE7,stroke:#15803D,color:#111827
  class A,B,C,D,E ask
  class B1,C1,C2,D1,E1 bad
  class F good
```

**The game.** The computer hides one of these reasons, or none:

```bash
uv run python scripts/mystery.py
uv run python scripts/mystery.py --case 3    # the same case for two players
```

## ⚡ What If Everything Breaks?

The [drill](results.md) does not ask politely. It kills the process while 20 senders are busy, lets 50 senders
stop in the middle of a sentence, and sends bodies that nobody should send.

The rule behind it: **an answer is a promise.** The inspector answers only after it has stored the request. So
after the crash, every request that got an answer has to be there.

**What still breaks it:** a power cut can take the last moments. That is in the [known limits](LIMITATIONS.md).

## 💬 What I Asked, What Changed

| What I asked for | What changed |
|---|---|
| more than the guide describes | signatures, forwarding, custom replies and the drill |
| the coding rules of [CLAUDE.md](../CLAUDE.md) | three settings, a health page and unused fields were deleted |
| say openly who did what | [AI assistance](AI_ASSISTANCE.md), with a column for what I have not reviewed |
| the pattern of my measurement lab | the drill, which found the skipped letter on its first run |

## 🏢 If This Were My Company's Infrastructure

It would not be ready. This is the order in which it would have to grow up:

| | Step | The risk it removes |
|---|---|---|
| 1 | An account for each person, instead of one shared password | nobody knows who looked at what |
| 2 | A limit for each sender | one loud sender pushes out all the others |
| 3 | A rule for personal data: what may be stored, and for how long | customer data in a debugging tool |
| 4 | A backup, restored once | a backup that nobody has restored is only a hope |
| 5 | An alarm when nothing arrives any more | silence looks like peace |

## 🎒 Things Worth Knowing Before Starting

1. **The same data is not the same bytes.** Signatures only know bytes.
2. **Limit what comes out, not only what comes in.**
3. **Note that something is done after it is done.**
4. **A polite restart is not a crash.** Test the rude one.
5. **A test that fails sometimes is telling the truth sometimes.**
6. **Look at the page.** All tests were green while a purple bar covered the buttons.
