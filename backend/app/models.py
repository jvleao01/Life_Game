from datetime import date, datetime, timezone

from sqlalchemy import Boolean, Date, DateTime, ForeignKey, Integer, LargeBinary, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(String(50), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    display_name: Mapped[str] = mapped_column(String(80))
    avatar_path: Mapped[str | None] = mapped_column(String(255), default=None)
    theme: Mapped[str] = mapped_column(String(10), default="dark")
    timezone: Mapped[str] = mapped_column(String(50), default="America/Sao_Paulo")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    last_decay_date: Mapped[date | None] = mapped_column(Date, default=None)

    attributes: Mapped[list["Attribute"]] = relationship(back_populates="user", order_by="Attribute.id")


class Attribute(Base):
    __tablename__ = "attributes"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    name: Mapped[str] = mapped_column(String(50))
    color: Mapped[str] = mapped_column(String(7))
    icon: Mapped[str] = mapped_column(String(40))
    image_path: Mapped[str | None] = mapped_column(String(255), default=None)
    xp_total: Mapped[int] = mapped_column(Integer, default=0)
    level: Mapped[int] = mapped_column(Integer, default=1)
    last_activity_date: Mapped[date] = mapped_column(Date)
    is_default: Mapped[bool] = mapped_column(Boolean, default=False)
    archived: Mapped[bool] = mapped_column(Boolean, default=False)

    user: Mapped[User] = relationship(back_populates="attributes")


class Task(Base):
    __tablename__ = "tasks"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    attribute_id: Mapped[int] = mapped_column(ForeignKey("attributes.id"), index=True)
    title: Mapped[str] = mapped_column(String(120))
    xp: Mapped[int] = mapped_column(Integer, default=10)
    recurrence_type: Mapped[str] = mapped_column(String(10))
    weekdays: Mapped[int] = mapped_column(Integer, default=0)
    due_date: Mapped[date | None] = mapped_column(Date, default=None)
    icon: Mapped[str | None] = mapped_column(String(40), default=None)
    image_path: Mapped[str | None] = mapped_column(String(255), default=None)
    archived: Mapped[bool] = mapped_column(Boolean, default=False)
    # Tarefas do casal: self | partner | together | date.
    mode: Mapped[str] = mapped_column(String(10), default="self", server_default="self")
    assignee_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), default=None)
    due_time: Mapped[str | None] = mapped_column(String(5), default=None)  # "HH:MM", só em encontros
    # Dia de criação no fuso de quem criou; nulo nas tarefas anteriores a esta coluna.
    created_on: Mapped[date | None] = mapped_column(Date, default=None)

    attribute: Mapped[Attribute] = relationship()


class TaskCompletion(Base):
    __tablename__ = "task_completions"
    __table_args__ = (UniqueConstraint("task_id", "date", name="uq_completion_task_date"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    task_id: Mapped[int] = mapped_column(ForeignKey("tasks.id"), index=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    # Atributo que recebeu o XP (a tarefa pode mudar de atributo depois).
    attribute_id: Mapped[int] = mapped_column(ForeignKey("attributes.id"), index=True)
    date: Mapped[date] = mapped_column(Date, index=True)
    xp_awarded: Mapped[int] = mapped_column(Integer)
    prev_activity_date: Mapped[date] = mapped_column(Date)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    task: Mapped[Task] = relationship()


class CompletionCredit(Base):
    """Quem teve o dia contado para a sequência por uma conclusão (nas tarefas do casal, os dois)."""

    __tablename__ = "completion_credits"
    __table_args__ = (UniqueConstraint("completion_id", "user_id", name="uq_credit_completion_user"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    completion_id: Mapped[int] = mapped_column(ForeignKey("task_completions.id"), index=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    date: Mapped[date] = mapped_column(Date, index=True)


class TaskMark(Base):
    """A parte de cada um numa tarefa "Juntos": ela só conclui quando os dois marcam."""

    __tablename__ = "task_marks"
    __table_args__ = (UniqueConstraint("task_id", "user_id", "date", name="uq_mark_task_user_date"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    task_id: Mapped[int] = mapped_column(ForeignKey("tasks.id"), index=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    date: Mapped[date] = mapped_column(Date)


class CoupleInvite(Base):
    __tablename__ = "couple_invites"

    id: Mapped[int] = mapped_column(primary_key=True)
    from_user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    to_user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    status: Mapped[str] = mapped_column(String(10), default="pending")  # pending|accepted|declined|cancelled
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    from_user: Mapped[User] = relationship(foreign_keys=[from_user_id])
    to_user: Mapped[User] = relationship(foreign_keys=[to_user_id])


class Couple(Base):
    """Parceria ativa (ended_at nulo) e o atributo Relacionamento que os dois compartilham."""

    __tablename__ = "couples"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_a_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)  # quem convidou
    user_b_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    attribute_id: Mapped[int] = mapped_column(ForeignKey("attributes.id"))
    last_decay_date: Mapped[date | None] = mapped_column(Date, default=None)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    ended_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), default=None)


class StoredImage(Base):
    """Imagem enviada, guardada no banco: o disco da hospedagem gratuita é apagado quando ela dorme."""

    __tablename__ = "stored_images"

    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    content_type: Mapped[str] = mapped_column(String(20))
    # O tamanho faz o MySQL usar MEDIUMBLOB (o BLOB comum só guarda 64 KB).
    data: Mapped[bytes] = mapped_column(LargeBinary(16_777_215))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class XpEvent(Base):
    __tablename__ = "xp_events"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    attribute_id: Mapped[int] = mapped_column(ForeignKey("attributes.id"), index=True)
    delta: Mapped[int] = mapped_column(Integer)
    reason: Mapped[str] = mapped_column(String(10))
    date: Mapped[date] = mapped_column(Date, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
