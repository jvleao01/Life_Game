from datetime import timedelta

from sqlalchemy import select

from app.models import Attribute
from tests.test_partner import make_shared_task, shared_id
from tests.test_progress import MONDAY, fake_clock  # noqa: F401  (relógio fixo em todos os testes daqui)


def complete(client, task_id: int):
    return client.post(f"/today/{task_id}/complete")


def shared_xp(client) -> int:
    attr_id = shared_id(client)
    return next(a for a in client.get("/attributes").json() if a["id"] == attr_id)["xp_total"]


def test_history_series_includes_partner_xp(couple):
    joao, maria = couple
    task = make_shared_task(joao, title="Bilhete")
    assert complete(joao, task["id"]).status_code == 201

    # O atributo pertence a quem convidou (João); a Maria precisa ver a mesma série.
    history = maria.get("/history?days=2").json()
    key = str(shared_id(maria))
    assert [p["attributes"][key] for p in history["series"]] == [0, 21]
    assert [d["count"] for d in history["completion_days"]] == [0, 0]  # o crédito é do João


def today_task(client, task_id: int) -> dict | None:
    return next((t for t in client.get("/today").json()["tasks"] if t["id"] == task_id), None)


def streak(client) -> int:
    return client.get("/dashboard").json()["streak"]


def test_partner_task_appears_only_for_assignee(couple):
    joao, maria = couple
    task = make_shared_task(joao, title="Massagem", mode="partner")
    seen = today_task(maria, task["id"])
    assert seen is not None and seen["requested_by"] == "Joao"
    assert today_task(joao, task["id"]) is None


def test_partner_cannot_complete_others_self_task(couple):
    joao, maria = couple
    task = make_shared_task(joao, title="Ligar")
    assert complete(maria, task["id"]).status_code == 404
    assert shared_xp(joao) == 0


def test_together_waits_for_both(couple):
    joao, maria = couple
    task = make_shared_task(joao, title="Caminhar", mode="together")
    first = complete(joao, task["id"])
    assert first.status_code == 201, first.text
    assert first.json()["waiting"] is True and first.json()["xp_awarded"] is None
    assert shared_xp(joao) == 0
    assert today_task(maria, task["id"])["partner_mark"] is True

    second = complete(maria, task["id"]).json()
    assert second["waiting"] is False and second["xp_awarded"] == 21
    assert shared_xp(joao) == 21
    assert today_task(joao, task["id"])["completed"] is True
    assert today_task(maria, task["id"])["completed"] is True


def test_together_second_mark_after_completion_is_noop(couple):
    joao, maria = couple
    task = make_shared_task(joao, mode="together")
    complete(joao, task["id"])
    complete(maria, task["id"])
    assert complete(joao, task["id"]).status_code == 409
    assert shared_xp(joao) == 21


def test_together_counts_streak_for_both_only_when_complete(couple):
    joao, maria = couple
    task = make_shared_task(joao, mode="together")
    complete(joao, task["id"])
    assert streak(joao) == 0
    complete(maria, task["id"])
    assert streak(joao) == 1 and streak(maria) == 1


def test_together_uses_lower_streak(couple, fake_clock):
    joao, maria = couple
    mente = next(a for a in joao.get("/attributes").json() if a["name"] == "Mente")
    solo = joao.post("/tasks", json={"title": "Ler", "attribute_id": mente["id"], "recurrence_type": "daily"}).json()
    for back in (3, 2, 1):
        fake_clock.go(MONDAY - timedelta(days=back))
        assert complete(joao, solo["id"]).status_code == 201
    fake_clock.go(MONDAY)

    task = make_shared_task(joao, mode="together")
    complete(joao, task["id"])
    assert complete(maria, task["id"]).json()["xp_awarded"] == 21  # menor sequência (Maria, 1), não 24


def test_date_one_marks_counts_for_both(couple):
    joao, maria = couple
    task = make_shared_task(
        maria, title="Jantar", mode="date", recurrence_type="once", due_date=MONDAY.isoformat(), due_time="20:00"
    )
    assert today_task(joao, task["id"])["due_time"] == "20:00"
    assert complete(maria, task["id"]).json()["xp_awarded"] == 21
    assert today_task(joao, task["id"])["completed"] is True
    assert streak(joao) == 1
    assert joao.delete(f"/today/{task['id']}/complete").status_code == 200
    assert shared_xp(joao) == 0
    assert streak(joao) == 0 and streak(maria) == 0


def test_undo_together_reverts_award(couple):
    joao, maria = couple
    task = make_shared_task(joao, mode="together")
    complete(joao, task["id"])
    complete(maria, task["id"])
    assert maria.delete(f"/today/{task['id']}/complete").status_code == 200
    assert shared_xp(joao) == 0
    seen = today_task(joao, task["id"])
    assert (seen["completed"], seen["my_mark"], seen["partner_mark"]) == (False, True, False)
    assert streak(joao) == 0


def test_couple_decay_applied_once(couple, fake_clock, db_session):
    from app.game.decay import decay_losses
    from app.models import XpEvent

    joao, maria = couple
    attr_id = shared_id(joao)
    last = MONDAY - timedelta(days=10)
    attr = db_session.get(Attribute, attr_id)
    attr.xp_total, attr.last_activity_date = 500, last
    db_session.commit()
    expected = -sum(loss for _, loss in decay_losses(500, last, MONDAY, MONDAY + timedelta(days=1)))
    assert expected < 0

    fake_clock.go(MONDAY + timedelta(days=1))
    maria.get("/dashboard")  # a convidada abre o app primeiro
    joao.get("/dashboard")
    maria.get("/dashboard")

    db_session.expire_all()
    deltas = db_session.scalars(
        select(XpEvent.delta).where(XpEvent.attribute_id == attr_id, XpEvent.reason == "decay")
    ).all()
    assert sum(deltas) == expected
    assert shared_xp(maria) == 500 + expected


def test_couple_decay_runs_when_only_invitee_opens(couple, fake_clock, db_session):
    _, maria = couple
    attr = db_session.get(Attribute, shared_id(maria))
    attr.xp_total, attr.last_activity_date = 500, MONDAY - timedelta(days=10)
    db_session.commit()
    fake_clock.go(MONDAY + timedelta(days=1))
    maria.get("/dashboard")  # como o resto do app, a queda roda ao abrir painel/missões/histórico
    assert shared_xp(maria) < 500


def test_together_with_both_marks_settles_on_today(couple, db_session):
    """Corrida: os dois marcaram ao mesmo tempo e nenhum viu a marca do outro."""
    from app.models import TaskMark, User

    joao, maria = couple
    task = make_shared_task(joao, mode="together")
    for name in ("joao", "maria"):
        uid = db_session.scalar(select(User.id).where(User.username == name))
        db_session.add(TaskMark(task_id=task["id"], user_id=uid, date=MONDAY))
    db_session.commit()

    seen = today_task(maria, task["id"])
    assert seen["completed"] is True and seen["xp_awarded"] == 21
    assert shared_xp(joao) == 21
    assert today_task(joao, task["id"])["completed"] is True  # não conclui duas vezes
    assert shared_xp(joao) == 21
    assert streak(joao) == 1 and streak(maria) == 1
