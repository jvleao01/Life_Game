import pytest
from pydantic import ValidationError

from app.config import DEV_JWT_SECRET, Settings


def test_default_secret_rejected_with_remote_database():
    with pytest.raises(ValidationError):
        Settings(_env_file=None, database_url="postgresql+psycopg://u:p@ep-x.neon.tech/db", jwt_secret=DEV_JWT_SECRET)


def test_default_secret_allowed_locally():
    Settings(_env_file=None, database_url="mysql+pymysql://root:@localhost/life_game", jwt_secret=DEV_JWT_SECRET)
    Settings(_env_file=None, database_url="sqlite://", jwt_secret=DEV_JWT_SECRET)


REMOTE = "postgresql+psycopg://u:p@ep-x.neon.tech/db"


def test_remote_database_accepts_strong_secret_and_invite():
    Settings(_env_file=None, database_url=REMOTE, jwt_secret="x" * 40, invite_code="convite-secreto")


def test_remote_database_requires_invite_code():
    with pytest.raises(ValidationError, match="INVITE_CODE"):
        Settings(_env_file=None, database_url=REMOTE, jwt_secret="x" * 40, invite_code="")


def test_remote_database_rejects_short_secret():
    with pytest.raises(ValidationError, match="JWT_SECRET"):
        Settings(_env_file=None, database_url=REMOTE, jwt_secret="curta", invite_code="convite-secreto")


@pytest.mark.parametrize("scheme", ["postgres", "postgresql"])
def test_provider_url_uses_installed_driver(scheme):
    url = f" {scheme}://u:p@ep-x.neon.tech/db?sslmode=require "
    s = Settings(_env_file=None, database_url=url, jwt_secret="x" * 40, invite_code="convite-secreto")
    assert s.database_url == "postgresql+psycopg://u:p@ep-x.neon.tech/db?sslmode=require"
