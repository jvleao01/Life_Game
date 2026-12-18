import os

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

import app.models  # noqa: F401  (registra as tabelas no metadata)
from app.config import normalize_database_url, settings

settings.bcrypt_rounds = 4  # testes rápidos
from app.db import Base, get_db, make_engine
from app.main import app


@pytest.fixture(autouse=True)
def _clean_auth_state(monkeypatch):
    from app import ratelimit

    ratelimit.login_limiter.clear()
    ratelimit.invite_limiter.clear()
    monkeypatch.setattr(settings, "invite_code", "")


@pytest.fixture
def engine():
    # LG_TEST_DATABASE_URL roda a suíte em outro banco. ATENÇÃO: apaga todas as tabelas dele.
    if url := os.environ.get("LG_TEST_DATABASE_URL"):
        eng = make_engine(normalize_database_url(url))
        Base.metadata.drop_all(eng)
    else:
        eng = create_engine(
            "sqlite://",
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )
    Base.metadata.create_all(eng)
    yield eng
    Base.metadata.drop_all(eng)
    eng.dispose()


@pytest.fixture
def db_session(engine):
    Session = sessionmaker(bind=engine, expire_on_commit=False)
    session = Session()
    yield session
    session.close()


@pytest.fixture
def client(engine):
    Session = sessionmaker(bind=engine, expire_on_commit=False)

    def override_get_db():
        session = Session()
        try:
            yield session
        finally:
            session.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


def _register(client, username: str, password: str = "segredo123") -> str:
    response = client.post(
        "/auth/register",
        json={"username": username, "password": password, "display_name": username.title()},
    )
    assert response.status_code == 201, response.text
    return response.json()["access_token"]


class AuthedClient:
    """Envia o header Authorization em todas as chamadas."""

    def __init__(self, client, token: str):
        self._client = client
        self.headers = {"Authorization": f"Bearer {token}"}

    def __getattr__(self, method):
        func = getattr(self._client, method)

        def call(*args, **kwargs):
            kwargs.setdefault("headers", {}).update(self.headers)
            return func(*args, **kwargs)

        return call


@pytest.fixture
def auth_client(client):
    return AuthedClient(client, _register(client, "joao"))


@pytest.fixture
def other_auth_client(client):
    return AuthedClient(client, _register(client, "maria"))


def make_couple(joao: AuthedClient, maria: AuthedClient, username: str = "maria") -> None:
    response = joao.post("/partner/invite", json={"username": username})
    assert response.status_code == 201, response.text
    response = maria.post(f"/partner/invites/{response.json()['id']}/accept")
    assert response.status_code == 200, response.text


@pytest.fixture
def couple(client):
    """João convidou e Maria aceitou: devolve (joao, maria)."""
    joao = AuthedClient(client, _register(client, "joao"))
    maria = AuthedClient(client, _register(client, "maria"))
    make_couple(joao, maria)
    return joao, maria
