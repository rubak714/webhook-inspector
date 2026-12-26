# 0003: Store and announce one request at a time

**Situation.** After a lost connection the page asks for "everything after the last request I saw". That
is only complete if request 6 is never announced after request 7.

**Decision.** One lock around storing and announcing.

**Why.** Honestly: [the experiment](../experiments.md#can-requests-be-announced-in-the-wrong-order) never saw a wrong order in normal
operation. It appears as soon as a storing thread is held up for a moment. A lost webhook that only
happens on a busy day is the worst kind of defect, so the order is guaranteed instead of likely.

**Alternatives.** Let the page ask for a few older requests each time: works, but "a few" is a guess.

**Price.** Requests are stored one after another. SQLite does that anyway.
