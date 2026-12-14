"""Ponto único de acesso ao relógio, para que os testes possam fixar a data."""

from datetime import date, datetime, timezone
from zoneinfo import ZoneInfo

from app.models import User


def now_utc() -> datetime:
    return datetime.now(timezone.utc)


def today_for(user: User) -> date:
    return now_utc().astimezone(ZoneInfo(user.timezone)).date()
