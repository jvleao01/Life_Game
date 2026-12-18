from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.models import Attribute, Task, User
from app.schemas import AttributeOut
from app.services.couple import active_couple, partner_id, shared_attribute_id


def not_found() -> HTTPException:
    return HTTPException(status.HTTP_404_NOT_FOUND, "Não encontrado")


def owned_attribute(db: Session, user: User, attribute_id: int) -> Attribute:
    """Atributo do usuário ou o do casal ativo dele."""
    attr = db.get(Attribute, attribute_id)
    if attr is None or attr.archived:
        raise not_found()
    if attr.user_id != user.id and attr.id != shared_attribute_id(db, user):
        raise not_found()
    return attr


def owned_task(db: Session, user: User, task_id: int) -> Task:
    """Tarefa do usuário ou qualquer tarefa do atributo do casal."""
    task = db.get(Task, task_id)
    if task is None or task.archived:
        raise not_found()
    shared = shared_attribute_id(db, user)
    if task.attribute_id == shared and shared is not None:
        return task
    # Fora do casal, só as próprias tarefas (inclui as de um casal encerrado, já arquivadas acima).
    if task.user_id != user.id:
        raise not_found()
    return task


def attribute_out_list(db: Session, user: User, attrs: list[Attribute]) -> list[AttributeOut]:
    couple = active_couple(db, user)
    partner_name = db.get(User, partner_id(couple, user)).display_name if couple else None
    return [
        AttributeOut.build(a, partner_name if couple and a.id == couple.attribute_id else None) for a in attrs
    ]
