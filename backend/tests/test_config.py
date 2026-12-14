import pytest
from pydantic import ValidationError

from app.config import DEV_JWT_SECRET, Settings


def test_default_secret_rejected_with_remote_database():
    with pytest.raises(ValidationError):
        Settings(_env_file=None, database_url="postgresql+psycopg://u:p@ep-x.neon.tech/db", jwt_secret=DEV_JWT_SECRET)


def test_default_secret_allowed_locally():
    Settings(_env_file=None, database_url="mysql+pymysql://root:@localhost/life_game", jwt_secret=DEV_JWT_SECRET)
    Settings(_env_file=None, database_url="sqlite://", jwt_secret=DEV_JWT_SECRET)


def test_custom_secret_allowed_with_remote_database():
    Settings(_env_file=None, database_url="postgresql+psycopg://u:p@ep-x.neon.tech/db", jwt_secret="x" * 40)
