from datetime import date, datetime
from typing import Literal
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.game.leveling import level_info


# ---------- Autenticação / perfil ----------

class RegisterIn(BaseModel):
    username: str = Field(min_length=3, max_length=50)
    password: str = Field(min_length=6, max_length=72)
    display_name: str = Field(min_length=1, max_length=80)
    invite_code: str = Field(default="", max_length=200)

    @field_validator("password")
    @classmethod
    def _bcrypt_limit(cls, value: str) -> str:
        # bcrypt aceita no máximo 72 bytes; acentos ocupam 2 bytes em UTF-8.
        if len(value.encode("utf-8")) > 72:
            raise ValueError("Senha muito longa (máximo 72 bytes)")
        return value


class LoginIn(BaseModel):
    username: str = Field(max_length=50)
    password: str = Field(max_length=200)


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    username: str
    display_name: str
    avatar_path: str | None
    theme: str
    timezone: str


def _check_timezone(value: str | None) -> str | None:
    if value is None:
        return value
    try:
        ZoneInfo(value)
    except (ZoneInfoNotFoundError, ValueError):
        raise ValueError("Fuso horário inválido")
    return value


class UserPatch(BaseModel):
    display_name: str | None = Field(default=None, min_length=1, max_length=80)
    theme: Literal["dark", "light"] | None = None
    timezone: str | None = None

    _tz = field_validator("timezone")(_check_timezone)


# ---------- Atributos ----------

HEX_COLOR = r"^#[0-9A-Fa-f]{6}$"


class AttributeIn(BaseModel):
    name: str = Field(min_length=1, max_length=50)
    color: str = Field(pattern=HEX_COLOR)
    icon: str = Field(min_length=1, max_length=40)
    image_path: str | None = Field(default=None, max_length=255)


class AttributePatch(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=50)
    color: str | None = Field(default=None, pattern=HEX_COLOR)
    icon: str | None = Field(default=None, min_length=1, max_length=40)
    image_path: str | None = Field(default=None, max_length=255)
    archived: bool | None = None


class AttributeOut(BaseModel):
    id: int
    name: str
    color: str
    icon: str
    image_path: str | None
    xp_total: int
    level: int
    xp_into_level: int
    xp_needed: int
    is_default: bool
    shared: bool = False
    partner_name: str | None = None

    @classmethod
    def build(cls, attr, partner_name: str | None = None) -> "AttributeOut":
        info = level_info(attr.xp_total)
        return cls(
            id=attr.id,
            name=attr.name,
            color=attr.color,
            icon=attr.icon,
            image_path=attr.image_path,
            xp_total=attr.xp_total,
            level=info.level,
            xp_into_level=info.xp_into_level,
            xp_needed=info.xp_needed,
            is_default=attr.is_default,
            shared=partner_name is not None,
            partner_name=partner_name,
        )


class AttributeBrief(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    color: str
    icon: str
    image_path: str | None


# ---------- Tarefas ----------

class TaskIn(BaseModel):
    title: str = Field(min_length=1, max_length=120)
    attribute_id: int
    xp: int = Field(default=10, ge=1, le=1000)
    recurrence_type: Literal["daily", "weekdays", "once"]
    weekdays: int = Field(default=0, ge=0, le=127)
    due_date: date | None = None
    icon: str | None = Field(default=None, max_length=40)
    image_path: str | None = Field(default=None, max_length=255)
    mode: Literal["self", "partner", "together", "date"] = "self"
    due_time: str | None = Field(default=None, pattern=r"^([01]\d|2[0-3]):[0-5]\d$")

    @model_validator(mode="after")
    def _check_recurrence(self):
        if self.recurrence_type == "weekdays" and self.weekdays == 0:
            raise ValueError("Escolha pelo menos um dia da semana")
        if self.recurrence_type == "once" and self.due_date is None:
            raise ValueError("Informe a data da tarefa")
        return self


class TaskOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    attribute_id: int
    xp: int
    recurrence_type: str
    weekdays: int
    due_date: date | None
    icon: str | None
    image_path: str | None
    archived: bool
    mode: str
    assignee_id: int | None
    due_time: str | None


# ---------- Progresso ----------

class TodayTask(TaskOut):
    attribute: AttributeBrief
    completed: bool
    xp_awarded: int | None
    requested_by: str | None = None  # quem pediu, nas tarefas "Parceiro(a)"
    my_mark: bool = False  # "Juntos": eu já marquei hoje
    partner_mark: bool = False  # "Juntos": o parceiro já marcou hoje


class TodayOut(BaseModel):
    date: date
    streak: int
    multiplier: float
    tasks: list[TodayTask]
    partner_name: str | None = None


class CompleteOut(BaseModel):
    xp_awarded: int | None
    waiting: bool = False  # "Juntos" marcada só por um: falta o parceiro
    attribute: AttributeOut


class UndoOut(BaseModel):
    attribute: AttributeOut


class CompletionDay(BaseModel):
    date: date
    count: int


class SeriesPoint(BaseModel):
    date: date
    attributes: dict[str, int]


class HistoryOut(BaseModel):
    completion_days: list[CompletionDay]
    series: list[SeriesPoint]


# ---------- Calendário ----------

class CalendarTask(BaseModel):
    id: int
    title: str
    mode: str
    color: str
    due_time: str | None
    completed: bool


class CalendarDay(BaseModel):
    date: date
    tasks: list[CalendarTask]


class CalendarOut(BaseModel):
    month: str
    has_partner: bool
    couple_attribute_id: int | None
    days: list[CalendarDay]


# ---------- Parceria ----------

class InviteIn(BaseModel):
    username: str = Field(min_length=1, max_length=50)


class PartnerBrief(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    display_name: str
    avatar_path: str | None


class InviteOut(BaseModel):
    id: int
    from_name: str
    to_name: str
    created_at: datetime

    @classmethod
    def build(cls, invite) -> "InviteOut":
        return cls(
            id=invite.id,
            from_name=invite.from_user.display_name,
            to_name=invite.to_user.display_name,
            created_at=invite.created_at,
        )


class PartnerOut(BaseModel):
    partner: PartnerBrief | None
    attribute_id: int | None
    incoming: list[InviteOut]
    outgoing: InviteOut | None


class DashboardOut(BaseModel):
    user: UserOut
    overall_level: int
    total_xp: int
    streak: int
    attributes: list[AttributeOut]
