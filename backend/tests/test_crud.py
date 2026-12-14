from sqlalchemy import select

from app.models import Task


def _attr_id(client, name="Mente") -> int:
    return next(a["id"] for a in client.get("/attributes").json() if a["name"] == name)


def _task_body(client, **overrides) -> dict:
    body = {"title": "Ler 20 páginas", "attribute_id": _attr_id(client), "recurrence_type": "daily"}
    body.update(overrides)
    return body


def test_list_default_attributes_with_level_info(auth_client):
    attrs = auth_client.get("/attributes").json()
    assert len(attrs) == 6
    assert attrs[0]["level"] == 1
    assert attrs[0]["xp_into_level"] == 0
    assert attrs[0]["xp_needed"] == 100


def test_create_custom_attribute(auth_client):
    response = auth_client.post("/attributes", json={"name": "Finanças", "color": "#0EA5E9", "icon": "Briefcase"})
    assert response.status_code == 201
    created = response.json()
    assert created["level"] == 1
    assert created["xp_needed"] == 100
    assert created["is_default"] is False
    assert len(auth_client.get("/attributes").json()) == 7


def test_attribute_bad_color(auth_client):
    response = auth_client.post("/attributes", json={"name": "X", "color": "vermelho", "icon": "Star"})
    assert response.status_code == 422


def test_patch_and_archive_attribute(auth_client):
    created = auth_client.post("/attributes", json={"name": "Finanças", "color": "#0EA5E9", "icon": "Briefcase"}).json()
    patched = auth_client.patch(f"/attributes/{created['id']}", json={"name": "Dinheiro"}).json()
    assert patched["name"] == "Dinheiro"
    auth_client.patch(f"/attributes/{created['id']}", json={"archived": True})
    assert len(auth_client.get("/attributes").json()) == 6


def test_cannot_archive_default_attribute(auth_client):
    response = auth_client.patch(f"/attributes/{_attr_id(auth_client)}", json={"archived": True})
    assert response.status_code == 400


def test_create_task_defaults(auth_client):
    response = auth_client.post("/tasks", json=_task_body(auth_client))
    assert response.status_code == 201
    task = response.json()
    assert task["xp"] == 10
    assert task["archived"] is False
    assert [t["id"] for t in auth_client.get("/tasks").json()] == [task["id"]]


def test_task_validation(auth_client):
    assert auth_client.post("/tasks", json=_task_body(auth_client, xp=0)).status_code == 422
    assert auth_client.post("/tasks", json=_task_body(auth_client, xp=1001)).status_code == 422
    assert auth_client.post("/tasks", json=_task_body(auth_client, title="")).status_code == 422
    assert auth_client.post(
        "/tasks", json=_task_body(auth_client, recurrence_type="weekdays", weekdays=0)
    ).status_code == 422
    assert auth_client.post("/tasks", json=_task_body(auth_client, recurrence_type="once")).status_code == 422
    assert auth_client.post(
        "/tasks", json=_task_body(auth_client, recurrence_type="weekdays", weekdays=128)
    ).status_code == 422


def test_patch_task(auth_client):
    task = auth_client.post("/tasks", json=_task_body(auth_client)).json()
    body = _task_body(auth_client, title="Ler 30 páginas", xp=20)
    patched = auth_client.patch(f"/tasks/{task['id']}", json=body).json()
    assert patched["title"] == "Ler 30 páginas"
    assert patched["xp"] == 20


def test_delete_archives_task(auth_client, db_session):
    task = auth_client.post("/tasks", json=_task_body(auth_client)).json()
    assert auth_client.delete(f"/tasks/{task['id']}").status_code == 204
    assert auth_client.get("/tasks").json() == []
    row = db_session.scalar(select(Task).where(Task.id == task["id"]))
    assert row.archived is True


def test_cannot_touch_other_users_task(auth_client, other_auth_client):
    task = auth_client.post("/tasks", json=_task_body(auth_client)).json()
    body = _task_body(other_auth_client)
    assert other_auth_client.patch(f"/tasks/{task['id']}", json=body).status_code == 404
    assert other_auth_client.delete(f"/tasks/{task['id']}").status_code == 404
    foreign_attr = _attr_id(auth_client)
    response = other_auth_client.post("/tasks", json=_task_body(other_auth_client, attribute_id=foreign_attr))
    assert response.status_code == 404
    assert other_auth_client.patch(f"/attributes/{foreign_attr}", json={"name": "x"}).status_code == 404
    assert other_auth_client.get("/tasks").json() == []
