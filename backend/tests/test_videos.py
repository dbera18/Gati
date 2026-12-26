"""Uploading, watching and removing workout videos."""

import pytest

from app import videos
from app.config import settings

MP4 = b"\x00\x00\x00\x18ftypmp42" + bytes(range(100))
RUN = {"activity_type": "run", "duration_s": 60}


@pytest.fixture
def folder(tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "video_uploads", True)
    monkeypatch.setattr(settings, "video_folder", str(tmp_path / "videos"))
    return tmp_path / "videos"


def upload(client, data=MP4):
    return client.post("/videos", content=data, headers={"Content-Type": "video/mp4"})


def test_uploads_are_off_by_default(client, monkeypatch):
    monkeypatch.setattr(settings, "video_uploads", False)
    assert client.get("/features").json() == {"video_uploads": False}
    assert upload(client).status_code == 403


def test_upload_attach_and_watch(client, folder):
    assert client.get("/features").json() == {"video_uploads": True}
    name = upload(client).json()["video"]
    activity = client.post("/activities", json={**RUN, "video": name})
    assert activity.status_code == 201
    assert client.get("/activities").json()[0]["video"] == name
    watched = client.get(f"/videos/{name}")
    assert watched.content == MP4
    assert watched.headers["content-type"] == "video/mp4"


def test_players_can_ask_for_part_of_a_video(client, folder):
    name = upload(client).json()["video"]
    part = client.get(f"/videos/{name}", headers={"Range": "bytes=4-7"})
    assert part.status_code == 206
    assert part.content == b"ftyp"


@pytest.mark.parametrize("data", [b"", b"abc", b"<html>not a video</html>"])
def test_other_files_are_refused_and_not_kept(client, folder, data):
    assert upload(client, data).status_code == 415
    assert list(folder.iterdir()) == []


def test_big_videos_are_refused_and_not_kept(client, folder, monkeypatch):
    monkeypatch.setattr(videos, "MAX_VIDEO_BYTES", 50)
    assert upload(client).status_code == 413
    assert list(folder.iterdir()) == []


@pytest.mark.parametrize("name", ["../.env", "a.mp4", "/etc/passwd"])
def test_made_up_names_are_refused(client, folder, name):
    assert client.post("/activities", json={**RUN, "video": name}).status_code == 422
    assert videos.video_path(name) is None


def test_video_must_exist_and_be_unused(client, folder):
    assert client.post("/activities", json={**RUN, "video": "0" * 32 + ".mp4"}).status_code == 400
    name = upload(client).json()["video"]
    assert client.post("/activities", json={**RUN, "video": name}).status_code == 201
    assert client.post("/activities", json={**RUN, "video": name}).status_code == 400


def test_removing_an_activity_deletes_its_video(client, folder, monkeypatch):
    monkeypatch.setattr(settings, "admin_key", "test-only-admin-key")
    name = upload(client).json()["video"]
    activity = client.post("/activities", json={**RUN, "video": name}).json()["id"]
    assert client.delete(f"/activities/{activity}", headers={"X-Admin-Key": "test-only-admin-key"}).status_code == 204
    assert list(folder.iterdir()) == []
