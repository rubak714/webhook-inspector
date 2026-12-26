"""SQLite storage.

One connection guarded by a lock. SQLite allows a single writer anyway, and the
app calls these methods from a thread pool so the event loop is never blocked.
"""

import json
import secrets
import sqlite3
import threading
import time
from dataclasses import dataclass

SCHEMA = """
CREATE TABLE IF NOT EXISTS bins (
    id              INTEGER PRIMARY KEY,
    hook_id         TEXT NOT NULL UNIQUE,
    view_id         TEXT NOT NULL UNIQUE,
    last_used_at    REAL NOT NULL,
    response_status INTEGER NOT NULL DEFAULT 200,
    response_type   TEXT NOT NULL DEFAULT 'application/json',
    response_body   TEXT NOT NULL DEFAULT '{"ok": true}',
    response_delay  REAL NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS requests (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    bin_id      INTEGER NOT NULL REFERENCES bins(id) ON DELETE CASCADE,
    received_at REAL NOT NULL,
    method      TEXT NOT NULL,
    path        TEXT NOT NULL,
    query       TEXT NOT NULL,
    headers     TEXT NOT NULL,
    client      TEXT NOT NULL,
    size        INTEGER NOT NULL,
    body        BLOB NOT NULL
);
CREATE INDEX IF NOT EXISTS requests_by_bin ON requests (bin_id, id);
"""

# Changes for databases that already exist. SQLite remembers how many have run.
MIGRATIONS = [
    """
    ALTER TABLE requests ADD COLUMN delivery_id TEXT;
    ALTER TABLE requests ADD COLUMN attempt INTEGER NOT NULL DEFAULT 1;
    """,
]

SUMMARY_COLUMNS = "id, received_at, method, path, query, headers, client, size, attempt"


@dataclass(frozen=True)
class Bin:
    id: int
    hook_id: str
    view_id: str
    last_used_at: float
    response_status: int
    response_type: str
    response_body: str
    response_delay: float


@dataclass(frozen=True)
class Captured:
    """One stored request. `headers` keeps order, case and duplicates."""

    id: int
    received_at: float
    method: str
    path: str
    query: str
    headers: list[tuple[str, str]]
    client: str
    size: int
    body: bytes = b""
    attempt: int = 1  # 2 or more when the sender delivers the same event again

    def header(self, name: str) -> str | None:
        name = name.lower()
        return next((v for k, v in self.headers if k.lower() == name), None)


def _captured(row: sqlite3.Row) -> Captured:
    data = dict(row)
    data["headers"] = [tuple(pair) for pair in json.loads(data["headers"])]
    return Captured(**data)


class Store:
    def __init__(self, path: str, max_requests_per_bin: int = 500):
        self.max_requests_per_bin = max_requests_per_bin
        self._lock = threading.Lock()
        self._db = sqlite3.connect(path, check_same_thread=False)
        self._db.row_factory = sqlite3.Row
        self._db.execute("PRAGMA journal_mode = WAL")
        self._db.execute("PRAGMA synchronous = NORMAL")
        self._db.execute("PRAGMA foreign_keys = ON")
        self._db.executescript(SCHEMA)
        done = self._db.execute("PRAGMA user_version").fetchone()[0]
        for number, change in enumerate(MIGRATIONS[done:], done + 1):
            self._db.executescript(f"BEGIN; {change} PRAGMA user_version = {number}; COMMIT;")

    def close(self) -> None:
        with self._lock:
            self._db.close()

    def create_bin(self) -> Bin:
        # Two unrelated secrets: whoever is given the hook URL can send but not read.
        hook_id, view_id = secrets.token_hex(10), secrets.token_urlsafe(18)
        with self._lock, self._db:
            row = self._db.execute(
                "INSERT INTO bins (hook_id, view_id, last_used_at) VALUES (?, ?, ?) RETURNING *",
                (hook_id, view_id, time.time()),
            ).fetchone()
        return Bin(**row)

    def bin_by_hook(self, hook_id: str) -> Bin | None:
        return self._bin("SELECT * FROM bins WHERE hook_id = ?", hook_id)

    def bin_by_view(self, view_id: str) -> Bin | None:
        return self._bin("SELECT * FROM bins WHERE view_id = ?", view_id)

    def _bin(self, sql: str, key: str) -> Bin | None:
        with self._lock:
            row = self._db.execute(sql, (key,)).fetchone()
        return Bin(**row) if row else None

    def set_response(self, bin_id: int, status: int, type_: str, body: str, delay: float) -> None:
        with self._lock, self._db:
            self._db.execute(
                "UPDATE bins SET response_status = ?, response_type = ?, response_body = ?,"
                " response_delay = ? WHERE id = ?",
                (status, type_, body, delay, bin_id),
            )

    def delete_bin(self, bin_id: int) -> None:
        with self._lock, self._db:
            self._db.execute("DELETE FROM bins WHERE id = ?", (bin_id,))

    def add_request(
        self,
        bin_id: int,
        *,
        method: str,
        path: str,
        query: str,
        headers: list[tuple[str, str]],
        client: str,
        body: bytes,
        delivery_id: str | None = None,
    ) -> Captured | None:
        """Save a request and drop the oldest ones over the limit.

        Returns None if the bin was deleted while the body was still arriving.
        """
        now = time.time()
        with self._lock, self._db:
            touched = self._db.execute(
                "UPDATE bins SET last_used_at = ? WHERE id = ?", (now, bin_id)
            )
            if touched.rowcount == 0:
                return None
            attempt = (
                1
                + self._db.execute(
                    "SELECT coalesce(max(attempt), 0) FROM requests"
                    " WHERE bin_id = ? AND delivery_id = ?",
                    (bin_id, delivery_id),
                ).fetchone()[0]
            )
            row = {
                "bin_id": bin_id,
                "received_at": now,
                "method": method,
                "path": path,
                "query": query,
                "headers": json.dumps(headers),
                "client": client,
                "size": len(body),
                "body": body,
                "delivery_id": delivery_id,
                "attempt": attempt,
            }
            cursor = self._db.execute(
                f"INSERT INTO requests ({', '.join(row)})"  # noqa: S608 (constants only)
                f" VALUES ({', '.join('?' * len(row))})",
                tuple(row.values()),
            )
            self._db.execute(
                "DELETE FROM requests WHERE bin_id = ? AND id <="
                " (SELECT id FROM requests WHERE bin_id = ? ORDER BY id DESC LIMIT 1 OFFSET ?)",
                (bin_id, bin_id, self.max_requests_per_bin),
            )
        return Captured(
            cursor.lastrowid, now, method, path, query, headers, client, len(body), body, attempt
        )

    def list_requests(
        self, bin_id: int, *, limit: int = 50, before: int | None = None, after: int | None = None
    ) -> list[Captured]:
        """Newest first, without bodies. With `after`, oldest first, for catching up."""
        order = "ASC" if after is not None else "DESC"
        with self._lock:
            rows = self._db.execute(
                f"SELECT {SUMMARY_COLUMNS} FROM requests"  # noqa: S608 (constants only)
                " WHERE bin_id = ? AND (? IS NULL OR id < ?) AND (? IS NULL OR id > ?)"
                f" ORDER BY id {order} LIMIT ?",
                (bin_id, before, before, after, after, limit),
            ).fetchall()
        return [_captured(row) for row in rows]

    def all_requests(self, bin_id: int) -> list[Captured]:
        """Every stored request of a bin with its body, oldest first."""
        with self._lock:
            rows = self._db.execute(
                f"SELECT {SUMMARY_COLUMNS}, body FROM requests"  # noqa: S608 (constants only)
                " WHERE bin_id = ? ORDER BY id",
                (bin_id,),
            ).fetchall()
        return [_captured(row) for row in rows]

    def get_request(self, bin_id: int, request_id: int) -> Captured | None:
        with self._lock:
            row = self._db.execute(
                f"SELECT {SUMMARY_COLUMNS}, body FROM requests"  # noqa: S608 (constants only)
                " WHERE bin_id = ? AND id = ?",
                (bin_id, request_id),
            ).fetchone()
        return _captured(row) if row else None

    def clear_requests(self, bin_id: int) -> int:
        with self._lock, self._db:
            return self._db.execute("DELETE FROM requests WHERE bin_id = ?", (bin_id,)).rowcount

    def purge_unused(self, older_than_seconds: float) -> int:
        """Delete bins that have received nothing for the given time."""
        cutoff = time.time() - older_than_seconds
        with self._lock, self._db:
            return self._db.execute("DELETE FROM bins WHERE last_used_at < ?", (cutoff,)).rowcount
