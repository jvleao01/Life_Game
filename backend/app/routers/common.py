from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.models import Attribute, Task, User


def not_found() -> HTTPException:
    return HTTPException(status.HTTP_404_NOT_FOUND, "Não encontrado")


def owned_attribute(db: Session, user: User, attribute_id: int) -> Attribute:
    attr = db.get(Attribute, attribute_id)
    if attr is None or attr.user_id != user.id or attr.archived:
        raise not_found()
    return attr


def owned_task(db: Session, user: User, task_id: int) -> Task:
    task = db.get(Task, task_id)
    if task is None or task.user_id != user.id or task.archived:
        raise not_found()
    return task
