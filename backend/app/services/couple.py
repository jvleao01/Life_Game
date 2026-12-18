"""Parceria: convite, aceite e as consultas de quem enxerga o atributo do casal."""

from datetime import date, timedelta

from fastapi import HTTPException, status
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.models import Attribute, Couple, CoupleInvite, Task, User, utcnow

SHARED_ATTRIBUTE = {"name": "Relacionamento", "color": "#EC4899", "icon": "Heart"}


def active_couple_of(db: Session, user_id: int) -> Couple | None:
    return db.scalar(
        select(Couple).where(
            Couple.ended_at.is_(None), or_(Couple.user_a_id == user_id, Couple.user_b_id == user_id)
        )
    )


def active_couple(db: Session, user: User) -> Couple | None:
    return active_couple_of(db, user.id)


def partner_id(couple: Couple, user: User) -> int:
    return couple.user_b_id if couple.user_a_id == user.id else couple.user_a_id


def shared_attribute_id(db: Session, user: User) -> int | None:
    couple = active_couple(db, user)
    return couple.attribute_id if couple else None


def visible_tasks(db: Session, user: User) -> list[Task]:
    """Tarefas não arquivadas do usuário e todas as do atributo do casal."""
    shared = shared_attribute_id(db, user)
    return list(
        db.scalars(
            select(Task)
            .where(or_(Task.user_id == user.id, Task.attribute_id == shared), Task.archived.is_(False))
            .order_by(Task.id)
        )
    )


def personal_relationship(db: Session, user: User) -> Attribute | None:
    defaults = list(
        db.scalars(
            select(Attribute)
            .where(Attribute.user_id == user.id, Attribute.is_default.is_(True), Attribute.archived.is_(False))
            .order_by(Attribute.id)
        )
    )
    shared = shared_attribute_id(db, user)
    defaults = [a for a in defaults if a.id != shared]
    for attr in defaults:
        if attr.name.strip().lower() == "relacionamento":
            return attr
    return defaults[-1] if defaults else None


def _conflict(message: str) -> HTTPException:
    return HTTPException(status.HTTP_409_CONFLICT, message)


def _pending_between(db: Session, a: int, b: int) -> CoupleInvite | None:
    return db.scalar(
        select(CoupleInvite).where(
            CoupleInvite.status == "pending",
            or_(
                (CoupleInvite.from_user_id == a) & (CoupleInvite.to_user_id == b),
                (CoupleInvite.from_user_id == b) & (CoupleInvite.to_user_id == a),
            ),
        )
    )


def send_invite(db: Session, user: User, username: str) -> CoupleInvite:
    # Mesmo critério do login: nome de usuário sem diferenciar maiúsculas.
    target = db.scalar(select(User).where(func.lower(User.username) == username.strip().lower()))
    if target is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Usuário não encontrado")
    if target.id == user.id:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Você não pode convidar a si mesmo")
    if active_couple(db, user):
        raise _conflict("Você já tem um parceiro(a)")
    if active_couple(db, target):
        raise _conflict("Essa pessoa já tem um parceiro(a)")
    if _pending_between(db, user.id, target.id):
        raise _conflict("Já existe um convite pendente")
    invite = CoupleInvite(from_user_id=user.id, to_user_id=target.id, status="pending")
    db.add(invite)
    db.commit()
    return invite


def _pending_invite(db: Session, invite_id: int, **who: int) -> CoupleInvite:
    invite = db.get(CoupleInvite, invite_id)
    if invite is None or invite.status != "pending" or any(getattr(invite, k) != v for k, v in who.items()):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Convite não encontrado")
    return invite


def accept_invite(db: Session, user: User, invite_id: int, today: date) -> Couple:
    invite = _pending_invite(db, invite_id, to_user_id=user.id)
    inviter = db.get(User, invite.from_user_id)
    if active_couple(db, user) or active_couple(db, inviter):
        raise _conflict("Um de vocês já tem um parceiro(a)")

    # Escolhe os atributos antigos antes de criar o novo: ele também é um "Relacionamento" padrão.
    olds = [personal_relationship(db, member) for member in (inviter, user)]
    shared = Attribute(
        user_id=inviter.id, xp_total=0, level=1, is_default=True, last_activity_date=today, **SHARED_ATTRIBUTE
    )
    db.add(shared)
    db.flush()
    for old in olds:
        if old is None:
            continue
        old.archived = True
        for task in db.scalars(select(Task).where(Task.attribute_id == old.id, Task.archived.is_(False))):
            task.attribute_id = shared.id
            task.mode = "self"

    couple = Couple(
        user_a_id=inviter.id, user_b_id=user.id, attribute_id=shared.id, last_decay_date=today - timedelta(days=1)
    )
    db.add(couple)
    invite.status = "accepted"
    involved = (inviter.id, user.id)
    for other in db.scalars(
        select(CoupleInvite).where(
            CoupleInvite.status == "pending",
            or_(CoupleInvite.from_user_id.in_(involved), CoupleInvite.to_user_id.in_(involved)),
        )
    ):
        other.status = "cancelled"
    db.commit()
    return couple


def decline_invite(db: Session, user: User, invite_id: int) -> None:
    _pending_invite(db, invite_id, to_user_id=user.id).status = "declined"
    db.commit()


def cancel_invite(db: Session, user: User, invite_id: int) -> None:
    _pending_invite(db, invite_id, from_user_id=user.id).status = "cancelled"
    db.commit()


def end_couple(db: Session, user: User) -> None:
    """Cada um fica com uma cópia do atributo (XP atual); as tarefas do casal são arquivadas."""
    couple = active_couple(db, user)
    if couple is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Você não tem um parceiro(a)")
    shared = db.get(Attribute, couple.attribute_id)
    tasks = list(db.scalars(select(Task).where(Task.attribute_id == shared.id, Task.archived.is_(False))))
    for member_id in (couple.user_a_id, couple.user_b_id):
        copy = Attribute(
            user_id=member_id,
            name=shared.name,
            color=shared.color,
            icon=shared.icon,
            image_path=shared.image_path,
            xp_total=shared.xp_total,
            level=shared.level,
            last_activity_date=shared.last_activity_date,
            is_default=True,
        )
        db.add(copy)
        db.flush()
        for task in tasks:
            if task.mode == "self" and task.user_id == member_id:
                task.attribute_id = copy.id
    for task in tasks:
        if task.mode != "self":
            task.archived = True
    shared.archived = True
    couple.ended_at = utcnow()
    db.commit()
