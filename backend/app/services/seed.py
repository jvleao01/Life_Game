from datetime import date

from sqlalchemy.orm import Session

from app.models import Attribute, User

DEFAULT_ATTRIBUTES: list[dict] = [
    {"name": "Saúde", "color": "#EF4444", "icon": "Dumbbell"},
    {"name": "Físico", "color": "#F97316", "icon": "HeartPulse"},
    {"name": "Energia", "color": "#EAB308", "icon": "BatteryCharging"},
    {"name": "Mente", "color": "#A855F7", "icon": "BookOpen"},
    {"name": "Foco", "color": "#22C55E", "icon": "Target"},
    {"name": "Relacionamento", "color": "#EC4899", "icon": "Heart"},
]


def create_default_attributes(db: Session, user: User, today: date) -> None:
    for spec in DEFAULT_ATTRIBUTES:
        db.add(Attribute(user_id=user.id, last_activity_date=today, is_default=True, **spec))
