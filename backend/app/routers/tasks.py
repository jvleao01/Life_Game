from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.orm import Session

from app.db import get_db
from app.models import Task, User
from app.routers.common import owned_attribute, owned_task
from app.schemas import TaskIn, TaskOut
from app.security import get_current_user
from app.services.couple import active_couple, partner_id, visible_tasks

router = APIRouter(prefix="/tasks", tags=["tasks"])


def _couple_fields(db: Session, user: User, body: TaskIn) -> dict:
    """Valida o tipo da tarefa e devolve as colunas a gravar (sem quem criou)."""
    attr = owned_attribute(db, user, body.attribute_id)
    couple = active_couple(db, user)
    if body.mode != "self" and (couple is None or attr.id != couple.attribute_id):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Esse tipo de tarefa só existe no atributo do casal")
    if body.mode == "date" and body.recurrence_type != "once":
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Encontro precisa de uma data")
    fields = body.model_dump()
    fields["assignee_id"] = partner_id(couple, user) if body.mode == "partner" else None
    if body.mode != "date":
        fields["due_time"] = None
    return fields


@router.get("", response_model=list[TaskOut])
def list_tasks(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return visible_tasks(db, user)


@router.post("", response_model=TaskOut, status_code=status.HTTP_201_CREATED)
def create_task(body: TaskIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    task = Task(user_id=user.id, **_couple_fields(db, user, body))
    db.add(task)
    db.commit()
    return task


@router.patch("/{task_id}", response_model=TaskOut)
def update_task(task_id: int, body: TaskIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    task = owned_task(db, user, task_id)
    for field, value in _couple_fields(db, user, body).items():
        setattr(task, field, value)
    db.commit()
    return task


@router.delete("/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
def archive_task(task_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    task = owned_task(db, user, task_id)
    task.archived = True
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
