"""The database file itself."""

import sqlite3

from webhook_inspector.store import MIGRATIONS, Store

# The tables of version 0.1.0, before there were migrations.
FIRST_VERSION = """
CREATE TABLE bins (
    id INTEGER PRIMARY KEY, hook_id TEXT NOT NULL UNIQUE, view_id TEXT NOT NULL UNIQUE,
    last_used_at REAL NOT NULL, response_status INTEGER NOT NULL DEFAULT 200,
    response_type TEXT NOT NULL DEFAULT 'application/json',
    response_body TEXT NOT NULL DEFAULT '{"ok": true}', response_delay REAL NOT NULL DEFAULT 0
);
CREATE TABLE requests (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    bin_id INTEGER NOT NULL REFERENCES bins(id) ON DELETE CASCADE,
    received_at REAL NOT NULL, method TEXT NOT NULL, path TEXT NOT NULL, query TEXT NOT NULL,
    headers TEXT NOT NULL, client TEXT NOT NULL, size INTEGER NOT NULL, body BLOB NOT NULL
);
INSERT INTO bins (hook_id, view_id, last_used_at) VALUES ('hook', 'view', 1);
INSERT INTO requests VALUES (7, 1, 1, 'POST', '/old', '', '[]', '', 2, x'6869');
"""


def test_a_database_of_the_first_version_keeps_its_requests(tmp_path):
    path = str(tmp_path / "old.db")
    old = sqlite3.connect(path)
    old.executescript(FIRST_VERSION)
    old.close()
    for _ in range(2):  # the second start finds nothing left to change
        store = Store(path)
        bin_ = store.bin_by_view("view")
        kept = store.get_request(bin_.id, 7)
        assert (kept.path, kept.body, kept.attempt) == ("/old", b"hi", 1)
        assert store._db.execute("PRAGMA user_version").fetchone()[0] == len(MIGRATIONS)
        store.close()
