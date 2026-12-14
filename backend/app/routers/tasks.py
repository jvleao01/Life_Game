from fastapi import APIRouter, Depends, Response, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import get_db
from app.models import Task, User
from app.routers.common import owned_attribute, owned_task
from app.schemas import TaskIn, TaskOut
from app.security import get_current_user

router = APIRouter(prefix="/tasks", tags=["tasks"])


@router.get("", response_model=list[TaskOut])
def list_tasks(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return db.scalars(
        select(Task).where(Task.user_id == user.id, Task.archived.is_(False)).order_by(Task.id)
    ).all()


@router.post("", response_model=TaskOut, status_code=status.HTTP_201_CREATED)
def create_task(body: TaskIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    owned_attribute(db, user, body.attribute_id)
    task = Task(user_id=user.id, **body.model_dump())
    db.add(task)
    db.commit()
    return task


@router.patch("/{task_id}", response_model=TaskOut)
def update_task(task_id: int, body: TaskIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    task = owned_task(db, user, task_id)
    owned_attribute(db, user, body.attribute_id)
    for field, value in body.model_dump().items():
        setattr(task, field, value)
    db.commit()
    return task


@router.delete("/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
def archive_task(task_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    task = owned_task(db, user, task_id)
    task.archived = True
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
