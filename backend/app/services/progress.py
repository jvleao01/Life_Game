"""Aplica as regras do jogo ao banco: concluir, desfazer e queda dos atributos."""

import math
from dataclasses import dataclass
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
from app.models import Attribute, CompletionCredit, Couple, Task, TaskCompletion, TaskMark, User, XpEvent
from app.routers.common import not_found, owned_task
from app.services.couple import active_couple, partner_id, shared_attribute_id, visible_tasks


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


def _claim_days(db: Session, model, row_id: int, previous: date | None, today: date) -> date | None:
    """Reserva os dias [previous + 1, today) para uma só requisição; devolve o primeiro, ou None."""
    yesterday = today - timedelta(days=1)
    if previous is None or previous + timedelta(days=1) > yesterday:
        return None
    claimed = db.execute(
        update(model)
        .where(model.id == row_id, model.last_decay_date == previous)
        .values(last_decay_date=yesterday)
        .execution_options(synchronize_session=False)
    ).rowcount
    if claimed != 1:
        db.rollback()  # outra requisição já processou; recarrega o estado atual
        return None
    return previous + timedelta(days=1)


def _decay_attribute(db: Session, attr: Attribute, start: date, today: date) -> None:
    for day, loss in decay_losses(attr.xp_total, attr.last_activity_date, start, today):
        _add_xp(db, attr, -loss, "decay", day)


def apply_couple_decay(db: Session, couple: Couple, today: date) -> None:
    """Queda do atributo do casal: uma vez por dia, seja qual for o parceiro que abriu o app."""
    start = _claim_days(db, Couple, couple.id, couple.last_decay_date, today)
    if start is None:
        return
    _decay_attribute(db, db.get(Attribute, couple.attribute_id), start, today)
    couple.last_decay_date = today - timedelta(days=1)
    db.commit()


def apply_decay(db: Session, user: User, today: date) -> None:
    """Processa a queda dos dias ainda não processados, de forma idempotente.

    `user.last_decay_date` é o último dia já processado; processamos
    [last_decay_date + 1, today) e marcamos ontem como processado.
    O atributo do casal tem o próprio controle (apply_couple_decay).
    """
    couple = active_couple(db, user)
    if user.last_decay_date is None:
        user.last_decay_date = today - timedelta(days=1)
        db.commit()
    else:
        start = _claim_days(db, User, user.id, user.last_decay_date, today)
        if start is not None:
            for attr in active_attributes(db, user):
                if couple is None or attr.id != couple.attribute_id:
                    _decay_attribute(db, attr, start, today)
            user.last_decay_date = today - timedelta(days=1)
            db.commit()
    if couple is not None:
        apply_couple_decay(db, couple, today)


def _active_days_of(db: Session, user_id: int) -> set[date]:
    return set(db.scalars(select(CompletionCredit.date).where(CompletionCredit.user_id == user_id).distinct()))


def active_days(db: Session, user: User) -> set[date]:
    return _active_days_of(db, user.id)


def streak_for(db: Session, user: User, today: date) -> int:
    return current_streak(active_days(db, user), today)


def completions_on(db: Session, task_ids: list[int], day: date) -> dict[int, TaskCompletion]:
    """Conclusões do dia por tarefa, de quem quer que tenha concluído (inclui o parceiro)."""
    if not task_ids:
        return {}
    rows = db.scalars(select(TaskCompletion).where(TaskCompletion.task_id.in_(task_ids), TaskCompletion.date == day))
    return {c.task_id: c for c in rows}


def is_actor(task: Task, user: User) -> bool:
    """Quem faz a tarefa: o criador (Eu), o parceiro pedido (Parceiro(a)) ou qualquer um do casal."""
    if task.mode == "self":
        return task.user_id == user.id
    if task.mode == "partner":
        return task.assignee_id == user.id
    return True  # together/date: owned_task já garante que a tarefa é do casal


def due_tasks(db: Session, user: User, day: date) -> list[Task]:
    return [
        t
        for t in visible_tasks(db, user)
        if not t.attribute.archived and is_actor(t, user) and is_due(t.recurrence_type, t.weekdays, t.due_date, day)
    ]


def marks_on(db: Session, task_ids: list[int], day: date) -> set[tuple[int, int]]:
    """(task_id, user_id) das marcações de tarefas "Juntos" no dia."""
    if not task_ids:
        return set()
    rows = db.execute(select(TaskMark.task_id, TaskMark.user_id).where(TaskMark.task_id.in_(task_ids), TaskMark.date == day))
    return {(task_id, user_id) for task_id, user_id in rows}


@dataclass
class CompleteResult:
    xp_awarded: int | None
    waiting: bool
    attribute: Attribute


def _actor_task(db: Session, user: User, task_id: int) -> Task:
    task = owned_task(db, user, task_id)
    if not is_actor(task, user):
        raise not_found()
    return task


def _already_done() -> HTTPException:
    return HTTPException(status.HTTP_409_CONFLICT, "Tarefa já concluída hoje")


def complete_task(db: Session, user: User, task_id: int, today: date) -> CompleteResult:
    task = _actor_task(db, user, task_id)
    if not is_due(task.recurrence_type, task.weekdays, task.due_date, today):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Tarefa não é de hoje")
    together = task.mode == "together"
    if together and (task_id, user.id) in marks_on(db, [task_id], today):
        raise HTTPException(status.HTTP_409_CONFLICT, "Você já marcou esta tarefa hoje")
    if task_id in completions_on(db, [task_id], today):
        raise _already_done()

    apply_decay(db, user, today)
    credited = [user.id]
    if task.mode in ("together", "date"):
        credited.append(partner_id(active_couple(db, user), user))
    if together:
        # Grava a minha parte antes de olhar a do parceiro: se os dois marcarem ao mesmo tempo,
        # quem gravar por último enxerga as duas marcas e fecha a tarefa.
        db.add(TaskMark(task_id=task.id, user_id=user.id, date=today))
        try:
            db.commit()
        except IntegrityError:  # duplo clique simultâneo
            db.rollback()
            raise HTTPException(status.HTTP_409_CONFLICT, "Você já marcou esta tarefa hoje")
        if (task_id, credited[1]) not in marks_on(db, [task_id], today):
            return CompleteResult(xp_awarded=None, waiting=True, attribute=task.attribute)
    return _finish(db, task, user.id, credited, today)


def _finish(db: Session, task: Task, finisher_id: int, credited: list[int], today: date) -> CompleteResult:
    """Conclui a tarefa: XP uma vez no atributo e o dia contado para cada um em `credited`."""
    attr = task.attribute
    # Nas tarefas do casal vale a menor sequência dos dois (contando hoje).
    streak = min(current_streak(_active_days_of(db, uid) | {today}, today) for uid in credited)
    # Arredonda .5 para cima (o round do Python arredonda 10.5 para 10).
    xp_awarded = math.floor(task.xp * streak_multiplier(streak) + 0.5)
    # Data de atividade "de antes de hoje": se outra tarefa do atributo já foi feita hoje,
    # herda a dela, para que desfazer em qualquer ordem volte à data original.
    earlier_today = db.scalar(
        select(TaskCompletion).where(TaskCompletion.attribute_id == attr.id, TaskCompletion.date == today)
    )
    completion = TaskCompletion(
        task_id=task.id,
        user_id=finisher_id,
        attribute_id=attr.id,
        date=today,
        xp_awarded=xp_awarded,
        prev_activity_date=earlier_today.prev_activity_date if earlier_today else attr.last_activity_date,
    )
    try:
        db.add(completion)
        db.flush()
        for uid in credited:
            db.add(CompletionCredit(completion_id=completion.id, user_id=uid, date=today))
        _add_xp(db, attr, xp_awarded, "task", today)
        attr.last_activity_date = today
        db.commit()
    except IntegrityError:  # duplo clique simultâneo, ou os dois fechando a mesma "Juntos"
        db.rollback()
        existing = completions_on(db, [task.id], today).get(task.id) if task.mode == "together" else None
        if existing is None:
            raise _already_done()
        return CompleteResult(xp_awarded=existing.xp_awarded, waiting=False, attribute=task.attribute)
    return CompleteResult(xp_awarded=xp_awarded, waiting=False, attribute=attr)


def settle_together(db: Session, user: User, tasks: list[Task], today: date) -> None:
    """Fecha as "Juntos" que já têm as duas marcas e nenhuma conclusão (sobra de uma corrida)."""
    couple = active_couple(db, user)
    pending = [t for t in tasks if t.mode == "together"]
    if couple is None or not pending:
        return
    ids = [t.id for t in pending]
    marks = marks_on(db, ids, today)
    done = completions_on(db, ids, today)
    other = partner_id(couple, user)
    for task in pending:
        if task.id not in done and (task.id, user.id) in marks and (task.id, other) in marks:
            _finish(db, task, user.id, [user.id, other], today)


def _revert(db: Session, completion: TaskCompletion, today: date) -> Attribute:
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
    return attr


def undo_completion(db: Session, user: User, task_id: int, today: date) -> Attribute:
    task = _actor_task(db, user, task_id)
    completion = completions_on(db, [task_id], today).get(task_id)
    attr = task.attribute
    if task.mode == "together":
        # Cada um desmarca a própria parte; se a tarefa já tinha fechado, o XP sai.
        mark = db.scalar(
            select(TaskMark).where(TaskMark.task_id == task_id, TaskMark.user_id == user.id, TaskMark.date == today)
        )
        if mark is None:
            raise not_found()
        db.delete(mark)
        if completion is not None:
            attr = _revert(db, completion, today)
    else:
        # Eu/Parceiro(a): só quem concluiu desfaz. Encontro: qualquer um do casal.
        if completion is None or (task.mode != "date" and completion.user_id != user.id):
            raise not_found()
        attr = _revert(db, completion, today)
    db.commit()
    return attr
