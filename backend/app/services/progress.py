"""Aplica as regras do jogo ao banco: concluir, desfazer e queda dos atributos."""

import math
from datetime import date, timedelta

from fastapi import HTTPException, status
from sqlalchemy import or_, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.game.decay import decay_losses
from app.game.leveling import level_info
from app.game.recurrence import is_due
from app.game.streak import current_streak
from app.game.streak import streak_multiplier
from app.models import Attribute, CompletionCredit, Task, TaskCompletion, User, XpEvent
from app.routers.common import owned_task
from app.services.couple import shared_attribute_id


def _add_xp(db: Session, attr: Attribute, delta: int, reason: str, day: date) -> int:
    """Soma `delta` ao atributo (piso 0), registra o evento e devolve o delta efetivo."""
    new_total = max(0, attr.xp_total + delta)
    effective = new_total - attr.xp_total
    attr.xp_total = new_total
    attr.level = level_info(new_total).level
    db.add(XpEvent(user_id=attr.user_id, attribute_id=attr.id, delta=effective, reason=reason, date=day))
    return effective


def active_attributes(db: Session, user: User) -> list[Attribute]:
    """Atributos do usuário mais o do casal (que pertence a quem convidou)."""
    shared = shared_attribute_id(db, user)
    return list(
        db.scalars(
            select(Attribute)
            .where(or_(Attribute.user_id == user.id, Attribute.id == shared), Attribute.archived.is_(False))
            .order_by(Attribute.id)
        )
    )


def apply_decay(db: Session, user: User, today: date) -> None:
    """Processa a queda dos dias ainda não processados, de forma idempotente.

    `user.last_decay_date` é o último dia já processado; processamos
    [last_decay_date + 1, today) e marcamos ontem como processado.
    """
    yesterday = today - timedelta(days=1)
    if user.last_decay_date is None:
        user.last_decay_date = yesterday
        db.commit()
        return
    previous = user.last_decay_date
    start = previous + timedelta(days=1)
    if start > yesterday:
        return
    # Reserva o processamento: só uma requisição concorrente consegue mover a data.
    claimed = db.execute(
        update(User)
        .where(User.id == user.id, User.last_decay_date == previous)
        .values(last_decay_date=yesterday)
        .execution_options(synchronize_session=False)
    ).rowcount
    if claimed != 1:
        db.rollback()  # outra requisição já processou; recarrega o estado atual
        return
    for attr in active_attributes(db, user):
        for day, loss in decay_losses(attr.xp_total, attr.last_activity_date, start, today):
            _add_xp(db, attr, -loss, "decay", day)
    user.last_decay_date = yesterday
    db.commit()


def active_days(db: Session, user: User) -> set[date]:
    return set(db.scalars(select(CompletionCredit.date).where(CompletionCredit.user_id == user.id).distinct()))


def streak_for(db: Session, user: User, today: date) -> int:
    return current_streak(active_days(db, user), today)


def completions_on(db: Session, task_ids: list[int], day: date) -> dict[int, TaskCompletion]:
    """Conclusões do dia por tarefa, de quem quer que tenha concluído (inclui o parceiro)."""
    if not task_ids:
        return {}
    rows = db.scalars(select(TaskCompletion).where(TaskCompletion.task_id.in_(task_ids), TaskCompletion.date == day))
    return {c.task_id: c for c in rows}


def due_tasks(db: Session, user: User, day: date) -> list[Task]:
    tasks = db.scalars(
        select(Task)
        .join(Attribute, Task.attribute_id == Attribute.id)
        .where(Task.user_id == user.id, Task.archived.is_(False), Attribute.archived.is_(False))
        .order_by(Task.id)
    )
    return [t for t in tasks if is_due(t.recurrence_type, t.weekdays, t.due_date, day)]


def complete_task(db: Session, user: User, task_id: int, today: date) -> TaskCompletion:
    task = owned_task(db, user, task_id)
    if not is_due(task.recurrence_type, task.weekdays, task.due_date, today):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Tarefa não é de hoje")
    if task_id in completions_on(db, [task_id], today):
        raise HTTPException(status.HTTP_409_CONFLICT, "Tarefa já concluída hoje")

    apply_decay(db, user, today)
    attr = task.attribute
    streak = current_streak(active_days(db, user) | {today}, today)
    # Arredonda .5 para cima (o round do Python arredonda 10.5 para 10).
    xp_awarded = math.floor(task.xp * streak_multiplier(streak) + 0.5)
    # Data de atividade "de antes de hoje": se outra tarefa do atributo já foi feita hoje,
    # herda a dela, para que desfazer em qualquer ordem volte à data original.
    earlier_today = db.scalar(
        select(TaskCompletion).where(TaskCompletion.attribute_id == attr.id, TaskCompletion.date == today)
    )
    completion = TaskCompletion(
        task_id=task.id,
        user_id=user.id,
        attribute_id=attr.id,
        date=today,
        xp_awarded=xp_awarded,
        prev_activity_date=earlier_today.prev_activity_date if earlier_today else attr.last_activity_date,
    )
    db.add(completion)
    db.flush()
    db.add(CompletionCredit(completion_id=completion.id, user_id=user.id, date=today))
    _add_xp(db, attr, xp_awarded, "task", today)
    attr.last_activity_date = today
    try:
        db.commit()
    except IntegrityError:  # duplo clique simultâneo
        db.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, "Tarefa já concluída hoje")
    return completion


def undo_completion(db: Session, user: User, task_id: int, today: date) -> Attribute:
    task = owned_task(db, user, task_id)
    completion = completions_on(db, [task_id], today).get(task_id)
    if completion is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Não encontrado")
    attr = db.get(Attribute, completion.attribute_id)  # quem recebeu o XP, mesmo se a tarefa mudou
    _add_xp(db, attr, -completion.xp_awarded, "undo", today)
    prev = completion.prev_activity_date
    for credit in db.scalars(select(CompletionCredit).where(CompletionCredit.completion_id == completion.id)):
        db.delete(credit)
    db.flush()
    db.delete(completion)
    db.flush()
    other_today = db.scalar(
        select(TaskCompletion.id).where(TaskCompletion.attribute_id == attr.id, TaskCompletion.date == today)
    )
    attr.last_activity_date = today if other_today else prev
    db.commit()
    return attr
