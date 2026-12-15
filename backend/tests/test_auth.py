from sqlalchemy import select

from app import ratelimit
from app.config import settings
from app.models import Attribute, User

EXPECTED = {
    "Saúde": "#EF4444",
    "Físico": "#F97316",
    "Energia": "#EAB308",
    "Mente": "#A855F7",
    "Foco": "#22C55E",
    "Relacionamento": "#EC4899",
}


def test_register_creates_six_default_attributes(auth_client, db_session):
    user = db_session.scalar(select(User).where(User.username == "joao"))
    attrs = db_session.scalars(select(Attribute).where(Attribute.user_id == user.id)).all()
    assert {a.name: a.color for a in attrs} == EXPECTED
    assert all(a.is_default for a in attrs)
    assert user.last_decay_date is not None


def test_register_duplicate_username(client):
    body = {"username": "joao", "password": "segredo123", "display_name": "Joao"}
    assert client.post("/auth/register", json=body).status_code == 201
    response = client.post("/auth/register", json=body)
    assert response.status_code == 409
    assert response.json()["detail"] == "Usuário já existe"


def test_register_short_password(client):
    body = {"username": "joao", "password": "123", "display_name": "Joao"}
    assert client.post("/auth/register", json=body).status_code == 422


def test_login_ok_and_wrong_password(auth_client, client):
    ok = client.post("/auth/login", json={"username": "joao", "password": "segredo123"})
    assert ok.status_code == 200
    assert ok.json()["token_type"] == "bearer"
    bad = client.post("/auth/login", json={"username": "joao", "password": "errada"})
    assert bad.status_code == 401
    assert bad.json()["detail"] == "Usuário ou senha inválidos"


def test_me_requires_token(client):
    assert client.get("/me").status_code == 401


def test_me_rejects_garbage_token(client):
    assert client.get("/me", headers={"Authorization": "Bearer lixo"}).status_code == 401


def test_me_returns_profile(auth_client):
    data = auth_client.get("/me").json()
    assert data["username"] == "joao"
    assert data["theme"] == "dark"
    assert data["timezone"] == "America/Sao_Paulo"


def test_patch_me_theme(auth_client):
    assert auth_client.patch("/me", json={"theme": "light"}).json()["theme"] == "light"
    assert auth_client.get("/me").json()["theme"] == "light"
    assert auth_client.patch("/me", json={"theme": "azul"}).status_code == 422
    assert auth_client.patch("/me", json={"timezone": "Mars/Base"}).status_code == 422


def test_long_multibyte_password_rejected_not_500(client):
    body = {"username": "joao", "password": "é" * 40, "display_name": "Joao"}  # 80 bytes
    response = client.post("/auth/register", json=body)
    assert response.status_code == 422


def _body(**extra):
    return {"username": "ana", "password": "segredo123", "display_name": "Ana", **extra}


def test_invite_code_required_when_configured(client, monkeypatch):
    monkeypatch.setattr(settings, "invite_code", "nosso-código")
    assert client.get("/auth/config").json() == {"invite_required": True}
    for body in (_body(), _body(invite_code="errado")):
        response = client.post("/auth/register", json=body)
        assert response.status_code == 403
        assert response.json()["detail"] == "Código de convite inválido"
    assert client.post("/auth/register", json=_body(invite_code=" nosso-código ")).status_code == 201


def test_invite_not_required_by_default(client):
    assert client.get("/auth/config").json() == {"invite_required": False}


def test_invite_guesses_are_limited(client, monkeypatch):
    monkeypatch.setattr(settings, "invite_code", "certo")
    for _ in range(ratelimit.invite_limiter.max_attempts):
        assert client.post("/auth/register", json=_body(invite_code="x")).status_code == 403
    assert client.post("/auth/register", json=_body(invite_code="certo")).status_code == 429


def test_login_blocked_after_many_failures(auth_client, client, monkeypatch):
    now = [1000.0]
    monkeypatch.setattr(ratelimit, "now", lambda: now[0])
    bad = {"username": "joao", "password": "errada"}
    good = {"username": "JOAO", "password": "segredo123"}
    for _ in range(ratelimit.login_limiter.max_attempts):
        assert client.post("/auth/login", json=bad).status_code == 401
    blocked = client.post("/auth/login", json=good)
    assert blocked.status_code == 429
    assert "Muitas tentativas" in blocked.json()["detail"]
    now[0] += ratelimit.login_limiter.window_seconds + 1
    assert client.post("/auth/login", json=good).status_code == 200


def test_successful_login_resets_failures(auth_client, client):
    bad = {"username": "joao", "password": "errada"}
    good = {"username": "joao", "password": "segredo123"}
    for _ in range(3):
        for _ in range(ratelimit.login_limiter.max_attempts - 1):
            assert client.post("/auth/login", json=bad).status_code == 401
        assert client.post("/auth/login", json=good).status_code == 200


def test_username_ignores_case(auth_client, client):
    # O celular costuma colocar a primeira letra em maiúscula.
    assert client.post("/auth/login", json={"username": "Joao", "password": "segredo123"}).status_code == 200
    assert client.post("/auth/register", json=_body(username="JOAO")).status_code == 409
