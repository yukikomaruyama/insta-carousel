import json

import pytest

from src import instagram, notion, publish

EXPIRED = "Instagram エラー 401: Error validating access token (code 190, subcode 0)"
NOT_READY = "Instagram エラー 400: Media ID is not available (code 9007, subcode 2207027)"


def test_bad_token_leaves_post_approved(monkeypatch, tmp_path):
    pending = tmp_path / "pending.json"
    pending.write_text(json.dumps({"page_id": "p", "files": ["a.jpg"]}))
    monkeypatch.setattr(publish, "PENDING", pending)
    monkeypatch.delenv("DRY_RUN", raising=False)
    monkeypatch.setattr(notion, "query", lambda *a: [{"id": "p", "properties": {}}])
    touched = []
    monkeypatch.setattr(notion, "update", lambda *a, **k: touched.append(a))
    monkeypatch.setattr(notion, "report_error", lambda *a, **k: touched.append(a))

    def bad():
        raise RuntimeError(EXPIRED)

    monkeypatch.setattr(instagram, "check_access", bad)
    with pytest.raises(SystemExit):
        publish.main()
    assert touched == []


def _fake(monkeypatch, errors):
    calls = []

    def call(*a, **k):
        calls.append(a)
        if errors:
            raise RuntimeError(errors.pop(0))
        return {"id": "1"}

    monkeypatch.setattr(instagram, "_call", call)
    monkeypatch.setattr(instagram.time, "sleep", lambda s: None)
    return calls


def test_retry_only_when_not_ready(monkeypatch):
    calls = _fake(monkeypatch, [NOT_READY, NOT_READY])
    assert instagram.publish_container("ig", "c") == {"id": "1"}
    assert len(calls) == 3


def test_no_retry_on_other_errors(monkeypatch):
    calls = _fake(monkeypatch, [EXPIRED])
    with pytest.raises(RuntimeError):
        instagram.publish_container("ig", "c")
    assert len(calls) == 1
