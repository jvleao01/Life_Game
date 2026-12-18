from sqlalchemy import select

from app.models import Attribute, User
from tests.conftest import AuthedClient, _register, make_couple


def relationship_attrs(client) -> list[dict]:
    return [a for a in client.get("/attributes").json() if a["name"] == "Relacionamento"]


def invite(client, username: str):
    return client.post("/partner/invite", json={"username": username})


def test_invite_and_accept_creates_shared_attribute_at_zero(auth_client, other_auth_client, db_session):
    joao_id = db_session.scalar(select(User.id).where(User.username == "joao"))
    old = db_session.scalar(select(Attribute).where(Attribute.user_id == joao_id, Attribute.name == "Relacionamento"))
    old.xp_total = 150
    db_session.commit()

    make_couple(auth_client, other_auth_client)

    joao_rel = relationship_attrs(auth_client)
    maria_rel = relationship_attrs(other_auth_client)
    assert len(joao_rel) == 1 and len(maria_rel) == 1
    assert joao_rel[0]["id"] == maria_rel[0]["id"] != old.id
    assert joao_rel[0]["xp_total"] == 0
    assert auth_client.get("/partner").json()["partner"]["display_name"] == "Maria"
    assert other_auth_client.get("/partner").json()["partner"]["display_name"] == "Joao"
    assert auth_client.get("/partner").json()["attribute_id"] == joao_rel[0]["id"]


def test_accept_moves_existing_relationship_tasks(auth_client, other_auth_client):
    maria_rel = relationship_attrs(other_auth_client)[0]
    created = other_auth_client.post(
        "/tasks", json={"title": "Flores", "attribute_id": maria_rel["id"], "recurrence_type": "daily"}
    ).json()

    make_couple(auth_client, other_auth_client)

    shared_id = relationship_attrs(auth_client)[0]["id"]
    for c in (auth_client, other_auth_client):
        tasks = {t["id"]: t for t in c.get("/tasks").json()}
        assert tasks[created["id"]]["attribute_id"] == shared_id


def test_invite_errors(client, auth_client, other_auth_client):
    assert invite(auth_client, "ninguem").status_code == 404
    assert invite(auth_client, "joao").status_code == 400
    assert invite(auth_client, "maria").status_code == 201
    assert invite(auth_client, "maria").status_code == 409
    assert invite(other_auth_client, "joao").status_code == 409  # pendente na outra direção

    ana = AuthedClient(client, _register(client, "ana"))
    bia = AuthedClient(client, _register(client, "bia"))
    make_couple(ana, bia, "bia")
    assert invite(auth_client, "ana").status_code == 409
    assert invite(ana, "joao").status_code == 409


def test_accept_fails_if_inviter_already_paired(client, auth_client, other_auth_client):
    ana = AuthedClient(client, _register(client, "ana"))
    to_maria = invite(auth_client, "maria").json()["id"]
    to_ana = invite(auth_client, "ana").json()["id"]
    assert ana.post(f"/partner/invites/{to_ana}/accept").status_code == 200

    response = other_auth_client.post(f"/partner/invites/{to_maria}/accept")
    assert response.status_code in (404, 409)
    assert other_auth_client.get("/partner").json()["partner"] is None
    assert len(relationship_attrs(other_auth_client)) == 1


def test_decline_and_cancel(client, auth_client, other_auth_client):
    first = invite(auth_client, "maria").json()["id"]
    assert other_auth_client.get("/partner").json()["incoming"][0]["from_name"] == "Joao"
    assert auth_client.post(f"/partner/invites/{first}/accept").status_code == 404  # não é o destinatário
    assert other_auth_client.post(f"/partner/invites/{first}/decline").status_code == 204
    assert other_auth_client.get("/partner").json()["incoming"] == []

    second = invite(auth_client, "maria").json()["id"]
    assert auth_client.get("/partner").json()["outgoing"]["to_name"] == "Maria"
    assert auth_client.post(f"/partner/invites/{second}/cancel").status_code == 204
    assert auth_client.get("/partner").json()["outgoing"] is None
    assert other_auth_client.post(f"/partner/invites/{second}/accept").status_code == 404
