from datetime import date

import pytest
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

import dados
from app.db import Base
from app.models import Attribute, StoredImage, User
from app.security import hash_password, verify_password


@pytest.fixture
def source(engine):
    with Session(engine) as db:
        user = User(username="Joao", password_hash=hash_password("antiga123"), display_name="João",
                    last_decay_date=date(2026, 12, 14))
        db.add(user)
        db.flush()
        db.add(Attribute(user_id=user.id, name="Mente", color="#A855F7", icon="BookOpen", xp_total=42,
                         last_activity_date=date(2026, 12, 14)))
        db.add(StoredImage(id="a" * 32, user_id=user.id, content_type="image/webp", data=b"\x00\xffimg"))
        db.commit()
    return engine


@pytest.fixture
def empty():
    eng = create_engine("sqlite://")
    Base.metadata.create_all(eng)
    return eng


def test_backup_and_restore_round_trip(source, empty, tmp_path):
    file = dados.save_backup(source, tmp_path)
    assert dados.restore_backup(empty, file)["users"] == 1
    with Session(empty) as db:
        assert db.scalar(select(User)).display_name == "João"
        assert db.scalar(select(Attribute)).xp_total == 42
        assert db.scalar(select(Attribute)).last_activity_date == date(2026, 12, 14)
        assert db.scalar(select(StoredImage)).data == b"\x00\xffimg"


def test_restore_refuses_database_with_users(source, tmp_path):
    file = dados.save_backup(source, tmp_path)
    with pytest.raises(dados.DataError, match="já tem"):
        dados.restore_backup(source, file)


def test_reset_password(source):
    dados.reset_password(source, "joao", "nova-senha")
    with Session(source) as db:
        assert verify_password("nova-senha", db.scalar(select(User)).password_hash)


def test_reset_password_unknown_user_or_weak_password(source):
    with pytest.raises(dados.DataError, match="não encontrado"):
        dados.reset_password(source, "ninguem", "nova-senha")
    with pytest.raises(dados.DataError, match="6"):
        dados.reset_password(source, "joao", "123")
