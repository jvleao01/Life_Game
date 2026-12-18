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
