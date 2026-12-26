import base64
import time

import pytest

from webhook_inspector.store import Store


@pytest.mark.parametrize("method", ["GET", "POST", "PUT", "PATCH", "DELETE", "HEAD", "OPTIONS"])
def test_every_method_is_captured(inspector, method):
    assert inspector.client.request(method, inspector.hook).status_code == 200
    assert inspector.latest()["method"] == method


def test_json_form_and_empty_bodies(inspector):
    inspector.client.post(inspector.hook, json={"a": [1, "é"]})
    body = inspector.latest()["body"]
    assert body["kind"] == "json"
    assert body["pretty"] == '{\n  "a": [\n    1,\n    "é"\n  ]\n}'

    inspector.client.post(inspector.hook, data={"name": "Ada L", "empty": ""})
    body = inspector.latest()["body"]
    assert (body["kind"], body["fields"]) == ("form", [["name", "Ada L"], ["empty", ""]])

    inspector.client.post(inspector.hook)
    assert inspector.latest()["body"]["kind"] == "empty"


def test_body_bytes_survive_unchanged(inspector):
    raw = bytes(range(256))
    inspector.client.post(inspector.hook, content=raw, headers={"Content-Type": "application/json"})
    assert inspector.latest_body() == raw
    assert inspector.latest()["body"]["kind"] == "binary"


def test_path_and_query_keep_their_encoding(inspector):
    inspector.client.get(f"{inspector.hook}/a%2Fb/c%20d?x=1&x=%20&y")
    request = inspector.latest()
    assert (request["path"], request["query"]) == ("/a%2Fb/c%20d", "x=1&x=%20&y")


def test_duplicate_headers_are_kept_in_order(inspector):
    inspector.client.get(inspector.hook, headers=[("X-Tag", "one"), ("X-Tag", "two")])
    tags = [value for name, value in inspector.latest()["headers"] if name.lower() == "x-tag"]
    assert tags == ["one", "two"]


def test_oversized_body_is_refused_and_not_stored(inspector):
    assert inspector.client.post(inspector.hook, content=b"x" * 10_000).status_code == 200
    assert inspector.client.post(inspector.hook, content=b"x" * 10_001).status_code == 413
    # No Content-Length to go by, so the limit has to be enforced while reading.
    chunks = (b"x" * 1000 for _ in range(11))
    assert inspector.client.post(inspector.hook, content=chunks).status_code == 413
    assert len(inspector.list()) == 1


def test_unknown_hook_is_404(client):
    assert client.post("/h/nope").status_code == 404


def test_only_the_newest_requests_are_kept(inspector):
    for n in range(8):
        inspector.client.get(f"{inspector.hook}/{n}")
    assert [r["path"] for r in inspector.list()] == ["/7", "/6", "/5", "/4", "/3"]


def test_paging_both_ways(inspector):
    for n in range(5):
        inspector.client.get(f"{inspector.hook}/{n}")
    ids = [r["id"] for r in inspector.list()]
    assert [r["id"] for r in inspector.list(limit=2, before=ids[1])] == ids[2:4]
    assert [r["id"] for r in inspector.list(after=ids[2])] == [ids[1], ids[0]]


def test_custom_reply(inspector):
    rule = {"status": 503, "content_type": "text/plain", "body": "later", "delay_seconds": 0.2}
    assert inspector.client.put(f"{inspector.api}/response", json=rule).status_code == 200
    started = time.perf_counter()
    response = inspector.client.post(inspector.hook)
    assert time.perf_counter() - started >= 0.2
    assert (response.status_code, response.text) == (503, "later")
    assert len(inspector.list()) == 1


def test_reply_cannot_be_html(inspector):
    rule = {"status": 200, "content_type": "text/html", "body": "<script>", "delay_seconds": 0}
    assert inspector.client.put(f"{inspector.api}/response", json=rule).status_code == 422


def test_204_reply_has_no_body(inspector):
    inspector.client.put(f"{inspector.api}/response", json={"status": 204, "body": "ignored"})
    response = inspector.client.post(inspector.hook)
    assert (response.status_code, response.content) == (204, b"")


def test_unused_bins_are_purged_with_their_requests(tmp_path):
    store = Store(str(tmp_path / "purge.db"))
    old, fresh = store.create_bin(), store.create_bin()
    details = {"method": "GET", "path": "", "query": "", "headers": [], "client": "", "body": b""}
    store.add_request(old.id, **details)
    store._db.execute("UPDATE bins SET last_used_at = last_used_at - 100 WHERE id = ?", (old.id,))
    store._db.commit()
    assert store.purge_unused(50) == 1
    assert store.bin_by_view(old.view_id) is None
    assert store.bin_by_view(fresh.view_id) is not None
    assert store._db.execute("SELECT count(*) FROM requests").fetchone()[0] == 0
    assert store.add_request(old.id, **details) is None
    store.close()


def test_data_survives_a_restart(tmp_path):
    path = str(tmp_path / "keep.db")
    first = Store(path)
    created = first.create_bin()
    first.close()
    second = Store(path)
    assert second.bin_by_hook(created.hook_id) == created
    second.close()


def test_export_holds_every_request_with_its_exact_bytes(inspector):
    assert inspector.client.get(f"{inspector.api}/export").json() == []
    bodies = [b"first", bytes(range(256))]
    for body in bodies:
        inspector.client.post(inspector.hook, content=body)
    response = inspector.client.get(f"{inspector.api}/export")
    assert response.headers["content-disposition"].startswith("attachment")
    assert [base64.b64decode(r["body_base64"]) for r in response.json()] == bodies
