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
