# 0004: One process and one SQLite file

**Situation.** This is a tool for one person or a small team that has to start with one command.

**Decision.** SQLite for the data, and the memory of the process for the live updates.

**Why.** Nothing to install, nothing to configure, and a backup is one file. The
[measured speed](../results.md#speed) is far above what a person debugging webhooks produces.

**Alternatives.** PostgreSQL and Redis: several servers could share the work, but a first start would take
three services.

**Price.** It cannot run with several worker processes, because a page would only hear about the requests of
its own process.
