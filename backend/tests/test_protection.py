"""Posting limits and removing posts."""

import pytest

from app.config import settings
from app.protection import RateLimiter

STORY = {"purpose": "for_myself", "body": "hello"}
KEY = "test-only-admin-key"


@pytest.fixture
def admin(monkeypatch):
    monkeypatch.setattr(settings, "admin_key", KEY)
    return {"X-Admin-Key": KEY}


def test_too_many_posts_are_refused(client):
    for _ in range(10):
        assert client.post("/stories", json=STORY).status_code == 201
    response = client.post("/stories", json=STORY)
    assert response.status_code == 429
    assert "try again" in response.json()["detail"]
    assert int(response.headers["Retry-After"]) > 0
    assert len(client.get("/stories").json()) == 10  # reading still works


def test_stories_and_activities_share_one_limit(client):
    for _ in range(10):
        client.post("/stories", json=STORY)
    assert client.post("/activities", json={"activity_type": "run", "duration_s": 60}).status_code == 429


def test_imports_are_limited(client):
    codes = [client.post("/activities/import", files={"file": ("a.txt", b"x")}).status_code for _ in range(21)]
    assert codes == [415] * 20 + [429]


def test_visitors_are_counted_separately_behind_a_proxy(client, monkeypatch):
    monkeypatch.setattr(settings, "behind_proxy", True)
    for _ in range(10):
        client.post("/stories", json=STORY, headers={"X-Forwarded-For": "1.1.1.1"})
    assert client.post("/stories", json=STORY, headers={"X-Forwarded-For": "1.1.1.1"}).status_code == 429
    assert client.post("/stories", json=STORY, headers={"X-Forwarded-For": "2.2.2.2"}).status_code == 201


def test_forwarded_header_is_ignored_without_a_proxy(client):
    for i in range(10):
        client.post("/stories", json=STORY, headers={"X-Forwarded-For": f"1.1.1.{i}"})
    assert client.post("/stories", json=STORY, headers={"X-Forwarded-For": "9.9.9.9"}).status_code == 429


def test_total_limit_stops_faked_addresses():
    limiter = RateLimiter(per_visitor=10, in_total=3, window_s=60)
    assert [limiter.seconds_to_wait(f"fake-{i}") > 0 for i in range(4)] == [False, False, False, True]


def test_limit_ends_after_the_window(monkeypatch):
    now = 1000.0
    monkeypatch.setattr("app.protection.time.monotonic", lambda: now)
    limiter = RateLimiter(per_visitor=1, in_total=100, window_s=60)
    assert limiter.seconds_to_wait("a") == 0
    assert limiter.seconds_to_wait("a") == 60
    now += 60
    assert limiter.seconds_to_wait("a") == 0


def test_owner_can_remove_posts(client, admin):
    story = client.post("/stories", json=STORY).json()["id"]
    activity = client.post("/activities", json={"activity_type": "run", "duration_s": 60}).json()["id"]
    assert client.delete(f"/stories/{story}", headers=admin).status_code == 204
    assert client.delete(f"/activities/{activity}", headers=admin).status_code == 204
    assert client.get("/stories").json() == []
    assert client.get("/activities").json() == []


def test_removing_a_missing_post(client, admin):
    assert client.delete("/stories/999", headers=admin).status_code == 404


@pytest.mark.parametrize("headers", [{}, {"X-Admin-Key": "wrong"}])
def test_others_cannot_remove_posts(client, admin, headers):
    story = client.post("/stories", json=STORY).json()["id"]
    assert client.delete(f"/stories/{story}", headers=headers).status_code == 403
    assert len(client.get("/stories").json()) == 1


def test_removing_is_off_when_no_key_is_set(client, monkeypatch):
    monkeypatch.setattr(settings, "admin_key", "")
    story = client.post("/stories", json=STORY).json()["id"]
    assert client.delete(f"/stories/{story}", headers={"X-Admin-Key": ""}).status_code == 403
