from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app import clock
from app.db import get_db
from app.game.streak import streak_multiplier
from app.models import User
from app.schemas import AttributeBrief, AttributeOut, CompleteOut, TodayOut, TodayTask, TaskOut, UndoOut
from app.security import get_current_user
from app.services import progress

router = APIRouter(prefix="/today", tags=["today"])


@router.get("", response_model=TodayOut)
def get_today(user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> TodayOut:
    today = clock.today_for(user)
    progress.apply_decay(db, user, today)
    due = progress.due_tasks(db, user, today)
    done = progress.completions_on(db, [t.id for t in due], today)
    streak = progress.streak_for(db, user, today)
    tasks = [
        TodayTask(
            **TaskOut.model_validate(t).model_dump(),
            attribute=AttributeBrief.model_validate(t.attribute),
            completed=t.id in done,
            xp_awarded=done[t.id].xp_awarded if t.id in done else None,
        )
        for t in due
    ]
    # Bônus que a próxima conclusão de hoje receberia.
    next_streak = streak if today in progress.active_days(db, user) else streak + 1
    return TodayOut(date=today, streak=streak, multiplier=streak_multiplier(next_streak), tasks=tasks)


@router.post("/{task_id}/complete", response_model=CompleteOut, status_code=status.HTTP_201_CREATED)
def complete(task_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> CompleteOut:
    completion = progress.complete_task(db, user, task_id, clock.today_for(user))
    return CompleteOut(xp_awarded=completion.xp_awarded, attribute=AttributeOut.build(completion.task.attribute))


@router.delete("/{task_id}/complete", response_model=UndoOut)
def undo(task_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> UndoOut:
    attr = progress.undo_completion(db, user, task_id, clock.today_for(user))
    return UndoOut(attribute=AttributeOut.build(attr))
