from tests.test_couple_progress import complete
from tests.test_partner import make_shared_task, shared_id
from tests.test_progress import MONDAY, fake_clock  # noqa: F401  (relógio fixo em 2026-12-14)


def day(data: dict, iso: str) -> dict:
    return next(d for d in data["days"] if d["date"] == iso)


def test_calendar_month_shape(couple):
    joao, _ = couple
    task = make_shared_task(joao, title="Bilhete")
    data = joao.get("/calendar?month=2026-12").json()
    assert data["month"] == "2026-12"
    assert len(data["days"]) == 31 and data["days"][0]["date"] == "2026-12-01"
    # A tarefa diária aparece de 14/12 (dia em que foi criada) até o fim do mês.
    with_task = [d["date"] for d in data["days"] if task["id"] in [t["id"] for t in d["tasks"]]]
    assert with_task == [f"2026-12-{n:02d}" for n in range(14, 32)]


def test_calendar_shows_date_on_its_day_for_both(couple):
    joao, maria = couple
    task = make_shared_task(
        maria, title="Jantar", mode="date", recurrence_type="once", due_date="2026-12-24", due_time="20:00"
    )
    for c in (joao, maria):
        data = c.get("/calendar?month=2026-12").json()
        hits = [(d["date"], t) for d in data["days"] for t in d["tasks"] if t["id"] == task["id"]]
        assert [h[0] for h in hits] == ["2026-12-24"]
        assert hits[0][1]["due_time"] == "20:00" and hits[0][1]["mode"] == "date"
        assert hits[0][1]["color"] == "#EC4899"


def test_calendar_marks_completed_past_day(couple):
    joao, maria = couple
    task = make_shared_task(joao, title="Bilhete")
    complete(joao, task["id"])
    data = joao.get("/calendar?month=2026-12").json()
    assert next(t for t in day(data, MONDAY.isoformat())["tasks"] if t["id"] == task["id"])["completed"] is True
    assert next(t for t in day(data, "2026-12-15")["tasks"] if t["id"] == task["id"])["completed"] is False


def test_calendar_bad_month(auth_client):
    assert auth_client.get("/calendar?month=2026-13").status_code == 422


def test_calendar_partner_flags(auth_client, other_auth_client):
    data = auth_client.get("/calendar?month=2026-12").json()
    assert data["has_partner"] is False and data["couple_attribute_id"] is None
    from tests.conftest import make_couple

    make_couple(auth_client, other_auth_client)
    data = auth_client.get("/calendar?month=2026-12").json()
    assert data["has_partner"] is True and data["couple_attribute_id"] == shared_id(auth_client)


def test_calendar_hides_task_before_it_was_created(couple, fake_clock):
    from datetime import timedelta

    joao, _ = couple
    task = make_shared_task(joao, title="Bilhete")
    data = joao.get("/calendar?month=2026-12").json()
    assert task["id"] not in [t["id"] for t in day(data, "2026-12-13")["tasks"]]
    assert task["id"] in [t["id"] for t in day(data, MONDAY.isoformat())["tasks"]]
    assert task["id"] in [t["id"] for t in day(data, (MONDAY + timedelta(days=1)).isoformat())["tasks"]]


def test_calendar_year_zero_is_invalid(auth_client):
    assert auth_client.get("/calendar?month=0000-01").status_code == 422
