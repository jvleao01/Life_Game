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


def shared_id(client) -> int:
    return client.get("/partner").json()["attribute_id"]


def make_shared_task(client, **overrides) -> dict:
    body = {"title": "Tarefa", "attribute_id": shared_id(client), "recurrence_type": "daily", "xp": 20}
    body.update(overrides)
    response = client.post("/tasks", json=body)
    assert response.status_code == 201, response.text
    return response.json()


def test_both_partners_can_edit_shared_task(couple):
    joao, maria = couple
    task = make_shared_task(joao, title="Flores")
    body = {"title": "Flores do campo", "attribute_id": task["attribute_id"], "recurrence_type": "daily"}
    response = maria.patch(f"/tasks/{task['id']}", json=body)
    assert response.status_code == 200, response.text
    assert response.json()["title"] == "Flores do campo"


def test_shared_attribute_shows_partner_name(couple):
    joao, _ = couple
    attrs = joao.get("/dashboard").json()["attributes"]
    shared = [a for a in attrs if a["shared"]]
    assert [a["partner_name"] for a in shared] == ["Maria"]
    assert all(a["partner_name"] is None for a in attrs if not a["shared"])


def test_task_mode_validation(couple):
    joao, maria = couple
    mente = next(a for a in joao.get("/attributes").json() if a["name"] == "Mente")
    personal = {"title": "X", "attribute_id": mente["id"], "recurrence_type": "daily", "mode": "together"}
    assert joao.post("/tasks", json=personal).status_code == 400

    shared = {"title": "Jantar", "attribute_id": shared_id(joao), "recurrence_type": "daily", "mode": "date"}
    assert joao.post("/tasks", json=shared).status_code == 400

    task = make_shared_task(joao, mode="partner")
    maria_id = maria.get("/me").json()["id"]
    assert task["assignee_id"] == maria_id

    date_task = make_shared_task(joao, mode="date", recurrence_type="once", due_date="2026-12-24", due_time="20:00")
    assert date_task["due_time"] == "20:00"
    assert make_shared_task(joao, due_time="20:00")["due_time"] is None  # só encontros guardam hora


def test_partner_cannot_see_other_personal_attributes(couple):
    joao, maria = couple
    mente = next(a for a in joao.get("/attributes").json() if a["name"] == "Mente")
    assert maria.patch(f"/attributes/{mente['id']}", json={"name": "Hack"}).status_code == 404
    personal = joao.post(
        "/tasks", json={"title": "Ler", "attribute_id": mente["id"], "recurrence_type": "daily"}
    ).json()
    assert personal["id"] not in [t["id"] for t in maria.get("/tasks").json()]


def test_end_gives_each_a_copy_with_current_xp(couple, db_session):
    joao, maria = couple
    attr = db_session.get(Attribute, shared_id(joao))
    attr.xp_total = 42
    db_session.commit()

    assert joao.delete("/partner").status_code == 204

    joao_rel, maria_rel = relationship_attrs(joao), relationship_attrs(maria)
    assert len(joao_rel) == 1 and len(maria_rel) == 1
    assert joao_rel[0]["id"] != maria_rel[0]["id"]
    assert joao_rel[0]["xp_total"] == maria_rel[0]["xp_total"] == 42
    assert not joao_rel[0]["shared"]
    assert joao.get("/partner").json()["partner"] is None
    assert maria.get("/partner").json()["partner"] is None
    assert maria.delete("/partner").status_code == 404


def test_after_end_shared_tasks_gone(couple):
    joao, maria = couple
    together = make_shared_task(joao, title="Caminhar", mode="together")
    mine = make_shared_task(joao, title="Ligar")
    joao.delete("/partner")

    for c in (joao, maria):
        assert together["id"] not in [t["id"] for t in c.get("/today").json()["tasks"]]
    body = {"title": "X", "attribute_id": together["attribute_id"], "recurrence_type": "daily"}
    assert maria.patch(f"/tasks/{together['id']}", json=body).status_code == 404

    joao_tasks = {t["id"]: t for t in joao.get("/tasks").json()}
    assert joao_tasks[mine["id"]]["attribute_id"] == relationship_attrs(joao)[0]["id"]
    assert mine["id"] not in [t["id"] for t in maria.get("/tasks").json()]


def test_new_couple_starts_at_zero_again(couple, db_session):
    joao, maria = couple
    attr = db_session.get(Attribute, shared_id(joao))
    attr.xp_total = 300
    db_session.commit()
    joao.delete("/partner")

    make_couple(joao, maria)
    rel = relationship_attrs(joao)
    assert len(rel) == 1 and rel[0]["shared"] and rel[0]["xp_total"] == 0


def test_accept_works_when_inviter_renamed_relationship(auth_client, other_auth_client):
    joao_rel = relationship_attrs(auth_client)[0]
    assert auth_client.patch(f"/attributes/{joao_rel['id']}", json={"name": "Namoro"}).status_code == 200
    maria_rel = relationship_attrs(other_auth_client)[0]
    flores = other_auth_client.post(
        "/tasks", json={"title": "Flores", "attribute_id": maria_rel["id"], "recurrence_type": "daily"}
    ).json()

    make_couple(auth_client, other_auth_client)

    shared = shared_id(auth_client)
    for c in (auth_client, other_auth_client):
        assert shared in [a["id"] for a in c.get("/attributes").json()]
        assert {t["id"]: t for t in c.get("/tasks").json()}[flores["id"]]["attribute_id"] == shared
    assert "Namoro" not in [a["name"] for a in auth_client.get("/attributes").json()]


def test_partner_editing_request_keeps_assignee(couple):
    joao, maria = couple
    task = make_shared_task(joao, title="Flores", mode="partner")
    maria_id = maria.get("/me").json()["id"]
    body = {"title": "Flores do campo", "attribute_id": task["attribute_id"], "recurrence_type": "daily", "mode": "partner"}
    response = maria.patch(f"/tasks/{task['id']}", json=body)
    assert response.status_code == 200, response.text
    assert response.json()["assignee_id"] == maria_id


def test_partner_cannot_move_task_into_own_attribute(couple):
    joao, maria = couple
    task = make_shared_task(joao, title="Ligar")
    foco = next(a for a in maria.get("/attributes").json() if a["name"] == "Foco")
    body = {"title": "Ligar", "attribute_id": foco["id"], "recurrence_type": "daily"}
    assert maria.patch(f"/tasks/{task['id']}", json=body).status_code == 400
    assert {t["id"]: t for t in joao.get("/tasks").json()}[task["id"]]["attribute_id"] == shared_id(joao)
