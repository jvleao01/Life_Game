from sqlalchemy import select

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
