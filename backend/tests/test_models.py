from datetime import date

import pytest
from sqlalchemy.exc import IntegrityError

from app.models import Attribute, Task, TaskCompletion, User


def test_completion_unique_per_day(db_session):
    user = User(username="joao", password_hash="x", display_name="Joao")
    db_session.add(user)
    db_session.flush()
    attr = Attribute(user_id=user.id, name="Mente", color="#A855F7", icon="BookOpen",
                     last_activity_date=date(2026, 12, 14))
    db_session.add(attr)
    db_session.flush()
    task = Task(user_id=user.id, attribute_id=attr.id, title="Ler", recurrence_type="daily")
    db_session.add(task)
    db_session.flush()

    def completion():
        return TaskCompletion(task_id=task.id, user_id=user.id, attribute_id=attr.id,
                              date=date(2026, 12, 14), xp_awarded=10, prev_activity_date=date(2026, 12, 14))

    db_session.add(completion())
    db_session.commit()  # a primeira é válida
    db_session.add(completion())
    with pytest.raises(IntegrityError):
        db_session.commit()


def test_defaults(db_session):
    user = User(username="ana", password_hash="x", display_name="Ana")
    db_session.add(user)
    db_session.commit()
    assert user.theme == "dark"
    assert user.timezone == "America/Sao_Paulo"
