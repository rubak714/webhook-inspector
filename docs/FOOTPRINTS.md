# 👣 Rubaiya's Engineering Footprints

A finished project shows the answer. This page shows the way there: the questions, the wrong turns and the
things that broke. Every claim links to a test, a report or an experiment.

> [!NOTE]
> Where it says "I asked", it was my request. Claude, an AI assistant, ran the experiments and wrote this page
> from the records of the project. My own runs are in the [learning journal](LEARNING_JOURNAL.md).

- 🌱 [Curiosity Before Code](#-curiosity-before-code)
- 🏺 [The Failure Museum](#-the-failure-museum)
- 🔍 [My Inner Detective](#-my-inner-detective)
- ⚡ [What If Everything Breaks?](#-what-if-everything-breaks)
- 💬 [What I Asked, What Changed](#-what-i-asked-what-changed)
- 🏢 [If This Were My Company's Infrastructure](#-if-this-were-my-companys-infrastructure)
- 🎒 [Things Worth Knowing Before Starting](#-things-worth-knowing-before-starting)

## 🌱 Curiosity Before Code

<table>
<tr><th width="180" align="left">Question</th><th width="330" align="left">Tempting answer</th><th width="330" align="left">What the test said</th></tr>
<tr><td>Can I store the parsed JSON and check the signature later?</td><td>of course, it is the same data</td><td><a href="experiments.md#is-parsed-json-good-enough">no, 6 of 8 signatures break</a></td></tr>
<tr><td>Is the lock around "store, then announce" needed?</td><td>surely</td><td><a href="experiments.md#can-requests-be-announced-in-the-wrong-order">never on a quiet computer, very much on a busy one</a></td></tr>
<tr><td>Is a body of 1 MB harmless?</td><td>yes, there is a limit</td><td><a href="incident-reports/02-body-that-grew.md">no, it could grow 900 times</a></td></tr>
<tr><td>Does a restart lose requests?</td><td>the test says no</td><td><a href="incident-reports/03-the-forgotten-request.md">the test was too polite</a></td></tr>
</table>

## 🏺 The Failure Museum

Real defects of this project. Nothing here was staged.

<table>
<tr><th width="150" align="left">Exhibit</th><th width="230" align="left">What it looked like</th><th width="230" align="left">What it really was</th><th width="230" align="left">Found by</th></tr>
<tr><td>🎲 <b>The lucky tab</b></td><td>a green test</td><td>it failed in 30 of 48 repetitions</td><td>the first run on GitHub</td></tr>
<tr><td>🎈 <b>The balloon</b></td><td>a small JSON body</td><td>90 MB of spaces</td><td>asking for the worst case</td></tr>
<tr><td>📮 <b>The skipped letter</b></td><td>a green test with a restart</td><td>noted as done before it was done</td><td>killing the server</td></tr>
<tr><td>💶 <b>The rounded price</b></td><td><code>10.0</code></td><td>the sender wrote <code>10.00</code></td><td>reading the code</td></tr>
<tr><td>🟪 <b>The purple bar</b></td><td>a new chart</td><td>two parts of the page shared the name <code>bar</code>, and the chart painted over the buttons</td><td>opening the page in a browser</td></tr>
<tr><td>🐧 <b>The wrong Bash</b></td><td>seven red tests on Windows</td><td><code>bash</code> there starts another system than Git Bash</td><td>running the tests on Windows</td></tr>
</table>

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

<table>
<tr><th width="280" align="left">What I asked for</th><th width="560" align="left">What changed</th></tr>
<tr><td>more than the guide describes</td><td>signatures, forwarding, custom replies and the drill</td></tr>
<tr><td>the coding rules of <a href="../CLAUDE.md">CLAUDE.md</a></td><td>three settings, a health page and unused fields were deleted</td></tr>
<tr><td>say openly who did what</td><td><a href="AI_ASSISTANCE.md">AI assistance</a>, with a column for what I have not reviewed</td></tr>
<tr><td>the pattern of my measurement lab</td><td>the drill, which found the skipped letter on its first run</td></tr>
</table>

## 🏢 If This Were My Company's Infrastructure

It would not be ready. This is the order in which it would have to grow up:

<table>
<tr><th width="60" align="left">No.</th><th width="390" align="left">Step</th><th width="390" align="left">The risk it removes</th></tr>
<tr><td>1</td><td>An account for each person, instead of one shared password</td><td>nobody knows who looked at what</td></tr>
<tr><td>2</td><td>A limit for each sender</td><td>one loud sender pushes out all the others</td></tr>
<tr><td>3</td><td>A rule for personal data: what may be stored, and for how long</td><td>customer data in a debugging tool</td></tr>
<tr><td>4</td><td>A backup, restored once</td><td>a backup that nobody has restored is only a hope</td></tr>
<tr><td>5</td><td>An alarm when nothing arrives any more</td><td>silence looks like peace</td></tr>
</table>

## 🎒 Things Worth Knowing Before Starting

1. **The same data is not the same bytes.** Signatures only know bytes.
2. **Limit what comes out, not only what comes in.**
3. **Note that something is done after it is done.**
4. **A polite restart is not a crash.** Test the rude one.
5. **A test that fails sometimes is telling the truth sometimes.**
6. **Look at the page.** All tests were green while a purple bar covered the buttons.
