"""Cria o banco definido em DATABASE_URL (.env), se ainda não existir. Usado pelo iniciar.bat."""

import sys

from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url
from sqlalchemy.exc import OperationalError

from app.config import settings


def main() -> int:
    url = make_url(settings.database_url)
    if url.get_backend_name() != "mysql":
        return 0  # SQLite/PostgreSQL: nada a fazer aqui
    name = url.database
    if not name or not name.replace("_", "").isalnum():
        print(f"Nome de banco inválido em DATABASE_URL: {name!r}")
        return 1
    # Conecta sem escolher banco. Tem de ser "" e não None: URL.set ignora valores None.
    engine = create_engine(url.set(database=""))
    try:
        with engine.connect() as conn:
            conn.execute(
                text(f"CREATE DATABASE IF NOT EXISTS `{name}` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci")
            )
    except OperationalError as exc:
        print("Não foi possível conectar ao MySQL:")
        print(f"  {exc.orig}")
        return 1
    finally:
        engine.dispose()
    print(f"Banco '{name}' pronto.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
