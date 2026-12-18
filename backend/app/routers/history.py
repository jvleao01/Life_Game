from datetime import timedelta

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app import clock
from app.db import get_db
from app.models import CompletionCredit, User, XpEvent
from app.schemas import CompletionDay, HistoryOut, SeriesPoint
from app.security import get_current_user
from app.services import progress

router = APIRouter(prefix="/history", tags=["history"])


@router.get("", response_model=HistoryOut)
def get_history(
    days: int = Query(30, ge=1, le=365),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> HistoryOut:
    today = clock.today_for(user)
    progress.apply_decay(db, user, today)
    start = today - timedelta(days=days - 1)
    dates = [start + timedelta(days=i) for i in range(days)]

    # Conclusões que contaram para o usuário (nas do casal, as do parceiro também contam para os dois).
    counts = dict(
        db.execute(
            select(CompletionCredit.date, func.count())
            .where(CompletionCredit.user_id == user.id, CompletionCredit.date >= start)
            .group_by(CompletionCredit.date)
        ).all()
    )

    # XP no fim de cada dia = XP atual - soma dos eventos posteriores a esse dia.
    attrs = progress.active_attributes(db, user)
    # Por atributo, não por usuário: o atributo do casal recebe XP dos dois.
    events = db.execute(
        select(XpEvent.attribute_id, XpEvent.date, func.sum(XpEvent.delta))
        .where(XpEvent.attribute_id.in_([a.id for a in attrs]), XpEvent.date > start)
        .group_by(XpEvent.attribute_id, XpEvent.date)
    ).all()
    deltas: dict[int, dict] = {}
    for attribute_id, day, total in events:
        deltas.setdefault(attribute_id, {})[day] = int(total)

    running = {a.id: a.xp_total for a in attrs}
    series: list[SeriesPoint] = []
    for day in reversed(dates):
        series.append(SeriesPoint(date=day, attributes={str(k): max(0, v) for k, v in running.items()}))
        for attr_id in running:
            running[attr_id] -= deltas.get(attr_id, {}).get(day, 0)
    series.reverse()

    return HistoryOut(
        completion_days=[CompletionDay(date=d, count=counts.get(d, 0)) for d in dates],
        series=series,
    )
