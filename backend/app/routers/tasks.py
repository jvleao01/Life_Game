from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.orm import Session

from app import clock
from app.db import get_db
from app.models import Task, User
from app.routers.common import owned_attribute, owned_task
from app.schemas import TaskIn, TaskOut
from app.security import get_current_user
from app.services.couple import active_couple, visible_tasks

router = APIRouter(prefix="/tasks", tags=["tasks"])


def _couple_fields(db: Session, user: User, body: TaskIn, creator_id: int) -> dict:
    """Valida o tipo da tarefa e devolve as colunas a gravar (sem quem criou)."""
    attr = owned_attribute(db, user, body.attribute_id)
    couple = active_couple(db, user)
    # Tarefa do parceiro: só pode ficar no atributo do casal, nunca ir para um atributo pessoal de quem edita.
    if creator_id != user.id and (couple is None or attr.id != couple.attribute_id):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Tarefas do parceiro(a) ficam no atributo do casal")
    if body.mode != "self" and (couple is None or attr.id != couple.attribute_id):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Esse tipo de tarefa só existe no atributo do casal")
    if body.mode == "date" and body.recurrence_type != "once":
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Encontro precisa de uma data")
    fields = body.model_dump()
    # "Parceiro(a)": quem faz é o outro em relação a quem criou (não a quem está editando).
    if body.mode == "partner":
        fields["assignee_id"] = couple.user_b_id if couple.user_a_id == creator_id else couple.user_a_id
    else:
        fields["assignee_id"] = None
    if body.mode != "date":
        fields["due_time"] = None
    return fields


@router.get("", response_model=list[TaskOut])
def list_tasks(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return visible_tasks(db, user)


@router.post("", response_model=TaskOut, status_code=status.HTTP_201_CREATED)
def create_task(body: TaskIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    task = Task(user_id=user.id, created_on=clock.today_for(user), **_couple_fields(db, user, body, user.id))
    db.add(task)
    db.commit()
    return task


@router.patch("/{task_id}", response_model=TaskOut)
def update_task(task_id: int, body: TaskIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    task = owned_task(db, user, task_id)
    for field, value in _couple_fields(db, user, body, task.user_id).items():
        setattr(task, field, value)
    db.commit()
    return task


@router.delete("/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
def archive_task(task_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    task = owned_task(db, user, task_id)
    task.archived = True
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
