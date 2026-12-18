import calendar as cal
from datetime import date

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import get_db
from app.game.recurrence import is_due
from app.models import TaskCompletion, User
from app.schemas import CalendarDay, CalendarOut, CalendarTask
from app.security import get_current_user
from app.services import progress
from app.services.couple import active_couple, visible_tasks

router = APIRouter(prefix="/calendar", tags=["calendar"])


@router.get("", response_model=CalendarOut)
def get_calendar(
    month: str = Query(pattern=r"^[1-9]\d{3}-(0[1-9]|1[0-2])$"),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> CalendarOut:
    year, month_number = map(int, month.split("-"))
    days = [date(year, month_number, d) for d in range(1, cal.monthrange(year, month_number)[1] + 1)]
    tasks = [t for t in visible_tasks(db, user) if not t.attribute.archived and progress.is_actor(t, user)]
    done = set(
        db.execute(
            select(TaskCompletion.task_id, TaskCompletion.date).where(
                TaskCompletion.task_id.in_([t.id for t in tasks]),
                TaskCompletion.date >= days[0],
                TaskCompletion.date <= days[-1],
            )
        ).all()
    ) if tasks else set()
    couple = active_couple(db, user)
    return CalendarOut(
        month=month,
        has_partner=couple is not None,
        couple_attribute_id=couple.attribute_id if couple else None,
        days=[
            CalendarDay(
                date=day,
                tasks=[
                    CalendarTask(
                        id=t.id,
                        title=t.title,
                        mode=t.mode,
                        color=t.attribute.color,
                        due_time=t.due_time,
                        completed=(t.id, day) in done,
                    )
                    for t in tasks
                    # Antes de a tarefa existir não há "não feita" a mostrar.
                    if (t.created_on is None or day >= t.created_on)
                    and is_due(t.recurrence_type, t.weekdays, t.due_date, day)
                ],
            )
            for day in days
        ],
    )
