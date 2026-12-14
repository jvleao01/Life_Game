from datetime import date, datetime, timezone

import pytest

from app import clock
from app.config import settings

PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 64


@pytest.fixture(autouse=True)
def fixed_clock(monkeypatch):
    monkeypatch.setattr(clock, "now_utc", lambda: datetime(2026, 12, 14, 15, 0, tzinfo=timezone.utc))


@pytest.fixture(autouse=True)
def upload_dir(tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "upload_dir", str(tmp_path))
    return tmp_path


def _complete_mente_task(client) -> int:
    attr_id = next(a["id"] for a in client.get("/attributes").json() if a["name"] == "Mente")
    task = client.post("/tasks", json={"title": "Ler", "attribute_id": attr_id, "recurrence_type": "daily", "xp": 20})
    client.post(f"/today/{task.json()['id']}/complete")
    return attr_id


def test_history_series_has_point_per_day(auth_client):
    attr_id = _complete_mente_task(auth_client)
    data = auth_client.get("/history?days=7").json()
    assert len(data["series"]) == 7
    assert data["series"][0]["date"] == "2026-12-08"
    assert data["series"][-1]["date"] == "2026-12-14"
    assert data["series"][-1]["attributes"][str(attr_id)] == 21
    assert data["series"][-2]["attributes"][str(attr_id)] == 0


def test_history_completion_days(auth_client):
    _complete_mente_task(auth_client)
    days = auth_client.get("/history?days=7").json()["completion_days"]
    assert len(days) == 7
    assert days[-1] == {"date": "2026-12-14", "count": 1}
    assert days[0]["count"] == 0


def test_history_days_bounds(auth_client):
    assert auth_client.get("/history?days=0").status_code == 422
    assert auth_client.get("/history?days=366").status_code == 422


def test_upload_png_ok(auth_client, upload_dir):
    response = auth_client.post("/uploads/image", files={"file": ("a.png", PNG, "image/png")})
    assert response.status_code == 201
    path = response.json()["path"]
    assert path.startswith("/uploads/") and path.endswith(".png")
    assert (upload_dir / path.removeprefix("/uploads/")).exists()


def test_upload_rejects_text_and_big_file(auth_client):
    text = auth_client.post("/uploads/image", files={"file": ("a.txt", b"oi", "text/plain")})
    assert text.status_code == 400
    assert text.json()["detail"] == "Imagem inválida"
    big = auth_client.post("/uploads/image", files={"file": ("a.png", PNG + b"\x00" * (6 * 1024 * 1024), "image/png")})
    assert big.status_code == 400


def test_upload_rejects_fake_png(auth_client):
    fake = auth_client.post("/uploads/image", files={"file": ("a.png", b"not really a png", "image/png")})
    assert fake.status_code == 400


def test_upload_requires_auth(client):
    assert client.post("/uploads/image", files={"file": ("a.png", PNG, "image/png")}).status_code == 401


def test_avatar_sets_user_path(auth_client):
    response = auth_client.post("/me/avatar", files={"file": ("a.png", PNG, "image/png")})
    assert response.status_code == 200
    assert response.json()["avatar_path"].startswith("/uploads/")
    assert auth_client.get("/me").json()["avatar_path"] == response.json()["avatar_path"]
