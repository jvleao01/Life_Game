from collections.abc import Iterator

from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.config import settings


class Base(DeclarativeBase):
    pass


def make_engine(url: str) -> Engine:
    options: dict = {"pool_pre_ping": True}
    if url.startswith("postgresql"):
        # Compatível com o pooler do Neon, que fecha conexões ociosas e não mantém prepared statements.
        options |= {"pool_recycle": 300, "connect_args": {"prepare_threshold": None}}
    return create_engine(url, **options)


# Conexão preguiçosa: o engine só conecta no primeiro uso.
engine = make_engine(settings.database_url)
SessionLocal = sessionmaker(bind=engine, expire_on_commit=False)


def get_db() -> Iterator[Session]:
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()
