# 0002: Two addresses for one inspector

**Situation.** Many inspectors use one ID for sending and reading. Whoever gets the address to send to can
also read everything that others have sent.

**Decision.** Two random IDs that have nothing to do with each other: one for sending, one for reading.

**Why.** The hook address is given away by design. It ends up in settings pages, logs and support tickets.

**Alternatives.** A login: safer, but then this needs accounts and passwords. One ID: simpler, and leaks.

**Price.** Whoever loses the reading address cannot get it back. The home page therefore remembers the last
eight in the browser. The server log shortens it, because a log is read by more people than the page.
