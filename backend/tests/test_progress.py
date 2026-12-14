from datetime import date, datetime, timedelta, timezone

import pytest
from sqlalchemy import func, select
from sqlalchemy.orm import sessionmaker

from app import clock
from app.models import Attribute, User, XpEvent
from app.services import progress
from tests.conftest import AuthedClient, _register

MONDAY = date(2026, 12, 14)


def noon_sp(d: date) -> datetime:
    # 15h UTC = 12h em São Paulo
    return datetime(d.year, d.month, d.day, 15, 0, tzinfo=timezone.utc)


class FakeClock:
    def __init__(self, now: datetime):
        self.now = now

    def go(self, d: date) -> None:
        self.now = noon_sp(d)


@pytest.fixture(autouse=True)
def fake_clock(monkeypatch):
    fc = FakeClock(noon_sp(MONDAY))
    monkeypatch.setattr(clock, "now_utc", lambda: fc.now)
    return fc


def attr(db, name: str) -> Attribute:
    db.expire_all()
    user = db.scalar(select(User).where(User.username == "joao"))
    return db.scalar(select(Attribute).where(Attribute.user_id == user.id, Attribute.name == name))


def set_xp(db, name: str, xp: int) -> None:
    a = attr(db, name)
    a.xp_total = xp
    db.commit()


def make_task(client, db, name="Mente", **overrides) -> int:
    body = {"title": "Tarefa", "attribute_id": attr(db, name).id, "recurrence_type": "daily", "xp": 20}
    body.update(overrides)
    response = client.post("/tasks", json=body)
    assert response.status_code == 201, response.text
    return response.json()["id"]


def test_today_lists_only_due_tasks(auth_client, db_session):
    daily = make_task(auth_client, db_session, title="Ler")
    make_task(auth_client, db_session, title="Quarta", recurrence_type="weekdays", weekdays=1 << 2)
    data = auth_client.get("/today").json()
    assert data["date"] == "2026-12-14"
    assert [t["id"] for t in data["tasks"]] == [daily]
    assert data["tasks"][0]["completed"] is False
    assert data["tasks"][0]["attribute"]["name"] == "Mente"


def test_complete_awards_xp_with_streak(auth_client, db_session):
    task = make_task(auth_client, db_session)
    response = auth_client.post(f"/today/{task}/complete")
    assert response.status_code == 201
    assert response.json()["xp_awarded"] == 21
    assert response.json()["attribute"]["xp_total"] == 21
    assert attr(db_session, "Mente").xp_total == 21
    today = auth_client.get("/today").json()
    assert today["tasks"][0]["completed"] is True
    assert today["tasks"][0]["xp_awarded"] == 21
    assert today["streak"] == 1


def test_second_day_streak_bonus(auth_client, db_session, fake_clock):
    task = make_task(auth_client, db_session)
    auth_client.post(f"/today/{task}/complete")
    fake_clock.go(MONDAY + timedelta(days=1))
    response = auth_client.post(f"/today/{task}/complete")
    assert response.json()["xp_awarded"] == 22  # 20 * 1.10


def test_complete_twice_conflict(auth_client, db_session):
    task = make_task(auth_client, db_session)
    auth_client.post(f"/today/{task}/complete")
    response = auth_client.post(f"/today/{task}/complete")
    assert response.status_code == 409
    assert response.json()["detail"] == "Tarefa já concluída hoje"
    assert attr(db_session, "Mente").xp_total == 21


def test_complete_not_due_today(auth_client, db_session):
    task = make_task(auth_client, db_session, recurrence_type="weekdays", weekdays=1 << 2)
    response = auth_client.post(f"/today/{task}/complete")
    assert response.status_code == 400
    assert response.json()["detail"] == "Tarefa não é de hoje"


def test_complete_other_users_task(auth_client, other_auth_client, db_session):
    task = make_task(auth_client, db_session)
    assert other_auth_client.post(f"/today/{task}/complete").status_code == 404


def test_undo_restores_xp_and_activity(client, db_session, fake_clock):
    fake_clock.go(MONDAY - timedelta(days=4))
    c = AuthedClient(client, _register(client, "joao"))
    task = make_task(c, db_session)
    before = attr(db_session, "Mente").last_activity_date
    assert before == MONDAY - timedelta(days=4)
    fake_clock.go(MONDAY)
    c.post(f"/today/{task}/complete")
    assert attr(db_session, "Mente").last_activity_date == MONDAY
    response = c.delete(f"/today/{task}/complete")
    assert response.status_code == 200
    mente = attr(db_session, "Mente")
    assert mente.xp_total == 0
    assert mente.last_activity_date == before
    undo_events = db_session.scalar(select(func.count()).select_from(XpEvent).where(XpEvent.reason == "undo"))
    assert undo_events == 1
    assert c.delete(f"/today/{task}/complete").status_code == 404


def test_undo_keeps_today_if_other_task_of_same_attribute_done(auth_client, db_session):
    first = make_task(auth_client, db_session, title="A")
    second = make_task(auth_client, db_session, title="B")
    auth_client.post(f"/today/{first}/complete")
    auth_client.post(f"/today/{second}/complete")
    auth_client.delete(f"/today/{second}/complete")
    assert attr(db_session, "Mente").last_activity_date == MONDAY


def test_decay_after_grace(client, db_session, fake_clock):
    fake_clock.go(date(2026, 12, 1))
    c = AuthedClient(client, _register(client, "joao"))
    set_xp(db_session, "Mente", 500)
    fake_clock.go(date(2026, 12, 5))
    data = c.get("/dashboard").json()
    mente = next(a for a in data["attributes"] if a["name"] == "Mente")
    assert mente["xp_total"] == 490  # perde 10 só no dia 04/12
    saude = next(a for a in data["attributes"] if a["name"] == "Saúde")
    assert saude["xp_total"] == 0


def test_dashboard_twice_applies_decay_once(client, db_session, fake_clock):
    fake_clock.go(date(2026, 12, 1))
    c = AuthedClient(client, _register(client, "joao"))
    set_xp(db_session, "Mente", 500)
    fake_clock.go(date(2026, 12, 10))
    first = c.get("/dashboard").json()
    events = db_session.scalar(select(func.count()).select_from(XpEvent).where(XpEvent.reason == "decay"))
    second = c.get("/dashboard").json()
    assert first == second
    assert db_session.scalar(select(func.count()).select_from(XpEvent).where(XpEvent.reason == "decay")) == events
    # dia seguinte processa mais um dia
    fake_clock.go(date(2026, 12, 11))
    c.get("/dashboard")
    assert db_session.scalar(
        select(func.count()).select_from(XpEvent).where(XpEvent.reason == "decay")
    ) == events + 1


def test_long_absence_floors_at_zero(client, db_session, fake_clock):
    fake_clock.go(date(2026, 10, 1))
    c = AuthedClient(client, _register(client, "joao"))
    set_xp(db_session, "Mente", 50)
    fake_clock.go(date(2026, 11, 30))
    mente = next(a for a in c.get("/dashboard").json()["attributes"] if a["name"] == "Mente")
    assert mente["xp_total"] == 0
    assert mente["level"] == 1


def test_today_uses_user_timezone(auth_client, fake_clock):
    fake_clock.now = datetime(2026, 12, 15, 2, 30, tzinfo=timezone.utc)  # 23h30 em SP, dia 14
    assert auth_client.get("/today").json()["date"] == "2026-12-14"


def test_dashboard_overall_level(auth_client, db_session):
    set_xp(db_session, "Saúde", 383)  # nível 3
    data = auth_client.get("/dashboard").json()
    assert data["overall_level"] == 1  # (3 + 1*5) // 6
    assert data["total_xp"] == 383
    assert data["user"]["username"] == "joao"
    assert data["streak"] == 0


# ---------- Correções da revisão final ----------

def decay_events(db) -> int:
    return db.scalar(select(func.count()).select_from(XpEvent).where(XpEvent.reason == "decay"))


def test_default_xp_task_gets_streak_bonus(auth_client, db_session):
    # 10 XP x 1.05 = 10.5 deve arredondar para 11 (não para 10, como o round bancário do Python)
    task = make_task(auth_client, db_session, xp=10)
    assert auth_client.post(f"/today/{task}/complete").json()["xp_awarded"] == 11


def test_undo_in_completion_order_restores_original_activity(client, db_session, fake_clock):
    fake_clock.go(MONDAY - timedelta(days=9))
    c = AuthedClient(client, _register(client, "joao"))
    first = make_task(c, db_session, title="A")
    second = make_task(c, db_session, title="B")
    fake_clock.go(MONDAY)
    c.post(f"/today/{first}/complete")
    c.post(f"/today/{second}/complete")
    c.delete(f"/today/{first}/complete")
    c.delete(f"/today/{second}/complete")
    assert attr(db_session, "Mente").last_activity_date == MONDAY - timedelta(days=9)


def test_undo_after_changing_task_attribute_reverts_original_attribute(auth_client, db_session):
    task = make_task(auth_client, db_session)
    auth_client.post(f"/today/{task}/complete")
    body = {"title": "Tarefa", "attribute_id": attr(db_session, "Foco").id, "recurrence_type": "daily", "xp": 20}
    assert auth_client.patch(f"/tasks/{task}", json=body).status_code == 200
    assert auth_client.delete(f"/today/{task}/complete").status_code == 200
    assert attr(db_session, "Mente").xp_total == 0
    assert attr(db_session, "Foco").xp_total == 0
    foco_undo = db_session.scalar(
        select(func.count()).select_from(XpEvent).where(
            XpEvent.reason == "undo", XpEvent.attribute_id == attr(db_session, "Foco").id
        )
    )
    assert foco_undo == 0


def test_concurrent_decay_is_written_once(client, engine, db_session, fake_clock):
    fake_clock.go(date(2026, 12, 1))
    _register(client, "joao")
    set_xp(db_session, "Mente", 500)
    Session = sessionmaker(bind=engine, expire_on_commit=False)
    s1, s2 = Session(), Session()
    u1 = s1.scalar(select(User).where(User.username == "joao"))
    u2 = s2.scalar(select(User).where(User.username == "joao"))  # ambos leem a data antiga
    progress.apply_decay(s1, u1, date(2026, 12, 10))
    first = decay_events(db_session)
    progress.apply_decay(s2, u2, date(2026, 12, 10))
    assert first == 6  # dias 04 a 09
    assert decay_events(db_session) == first
    s1.close()
    s2.close()
