import io
from datetime import datetime, timezone

import pytest
from PIL import Image
from sqlalchemy import select

from app import clock
from app.config import settings
from app.models import StoredImage


def make_image(fmt="PNG", size=(40, 30), **save) -> bytes:
    buffer = io.BytesIO()
    Image.new("RGB", size, "red").save(buffer, fmt, **save)
    return buffer.getvalue()


PNG = make_image()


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


def test_upload_is_stored_in_database_and_served(auth_client, client, db_session, upload_dir):
    response = auth_client.post("/uploads/image", files={"file": ("a.png", PNG, "image/png")})
    assert response.status_code == 201
    path = response.json()["path"]
    assert path.startswith("/uploads/") and path.endswith(".webp")
    assert list(upload_dir.iterdir()) == []  # nada depende do disco do servidor
    assert db_session.scalar(select(StoredImage)) is not None
    served = client.get(path)
    assert served.status_code == 200
    assert served.headers["content-type"] == "image/webp"
    assert Image.open(io.BytesIO(served.content)).size == (40, 30)


def test_upload_is_shrunk_and_loses_metadata(auth_client, client):
    exif = Image.Exif()
    exif[0x0112] = 6  # foto tirada com o celular em pé
    exif[0x010F] = "Marca do celular"
    photo = make_image("JPEG", (3000, 2000), exif=exif)
    path = auth_client.post("/uploads/image", files={"file": ("f.jpg", photo, "image/jpeg")}).json()["path"]
    image = Image.open(io.BytesIO(client.get(path).content))
    assert image.size == (341, 512)  # girada e reduzida
    assert len(image.getexif()) == 0


def test_old_images_on_disk_are_still_served(client, upload_dir):
    name = "a" * 32 + ".png"
    (upload_dir / name).write_bytes(PNG)
    assert client.get(f"/uploads/{name}").content == PNG


def test_unknown_or_unsafe_image_is_404(client, upload_dir):
    (upload_dir / "segredo.txt").write_text("x")
    for name in ("b" * 32 + ".webp", "segredo.txt", "..%2F.env"):
        assert client.get(f"/uploads/{name}").status_code == 404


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
