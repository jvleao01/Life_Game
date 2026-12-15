"""Backup, restauração e redefinição de senha.

  python dados.py backup [--site]
  python dados.py restaurar ARQUIVO [--site]
  python dados.py redefinir-senha USUARIO [--site]

Sem --site usa o banco do .env (este computador). Com --site usa o DATABASE_URL do arquivo .env.site.
"""

import argparse
import base64
import getpass
import gzip
import json
import sys
from datetime import date, datetime, timezone
from pathlib import Path

from dotenv import dotenv_values
from sqlalchemy import Date, DateTime, Engine, LargeBinary, func, insert, select, text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.config import normalize_database_url, settings
from app.db import Base, make_engine
from app.models import User
from app.schemas import RegisterIn
from app.security import hash_password

HERE = Path(__file__).parent
FORMAT = 1


class DataError(Exception):
    """Erro com mensagem pronta para mostrar ao usuário."""


def _encode(value):
    if isinstance(value, (date, datetime)):
        return value.isoformat()
    if isinstance(value, bytes):
        return base64.b64encode(value).decode("ascii")
    return value


def _decode(column, value):
    if value is None:
        return None
    if isinstance(column.type, DateTime):
        parsed = datetime.fromisoformat(value)
        return parsed if parsed.tzinfo else parsed.replace(tzinfo=timezone.utc)
    if isinstance(column.type, Date):
        return date.fromisoformat(value)
    if isinstance(column.type, LargeBinary):
        return base64.b64decode(value)
    return value


def save_backup(engine: Engine, folder: Path) -> Path:
    if engine.dialect.name != "sqlite":
        engine = engine.execution_options(isolation_level="REPEATABLE READ")  # foto única do banco
    with engine.connect() as conn:
        tables = {
            table.name: [{k: _encode(v) for k, v in row.items()} for row in conn.execute(select(table).order_by(table.c.id)).mappings()]
            for table in Base.metadata.sorted_tables
        }
    folder.mkdir(parents=True, exist_ok=True)
    file = folder / f"life_game-{datetime.now():%Y%m%d-%H%M%S}.json.gz"
    partial = file.with_suffix(".parcial")
    with gzip.open(partial, "wt", encoding="utf-8") as out:
        json.dump({"formato": FORMAT, "tabelas": tables}, out, ensure_ascii=False)
    partial.replace(file)
    return file


def restore_backup(engine: Engine, file: Path) -> dict[str, int]:
    """Restaura num banco vazio, tudo ou nada."""
    try:
        with gzip.open(file, "rt", encoding="utf-8") as source:
            content = json.load(source)
        tables = content["tabelas"]
        valid = content["formato"] == FORMAT
    except (OSError, EOFError, ValueError, KeyError, TypeError) as exc:
        raise DataError(f"Não consegui ler o backup: {exc}")
    if not valid:
        raise DataError("Este backup é de outra versão do app")
    counts = {}
    with engine.begin() as conn:
        if conn.scalar(select(func.count()).select_from(User)):
            raise DataError("O banco de destino já tem contas. A restauração só é feita num banco vazio")
        for table in Base.metadata.sorted_tables:
            rows = [{c.name: _decode(c, row[c.name]) for c in table.columns if c.name in row}
                    for row in tables.get(table.name, [])]
            for row in rows:  # uma por vez: imagens podem passar do limite de pacote do MySQL
                conn.execute(insert(table), row)
            counts[table.name] = len(rows)
            if rows and engine.dialect.name == "postgresql" and isinstance(rows[0]["id"], int):
                conn.execute(text("SELECT setval(pg_get_serial_sequence(:t, 'id'), :m)"),
                             {"t": table.name, "m": max(row["id"] for row in rows)})
    return counts


def reset_password(engine: Engine, username: str, password: str) -> None:
    try:
        RegisterIn(username="usuario", password=password, display_name="x")
    except ValueError:
        raise DataError("A senha precisa ter pelo menos 6 caracteres e no máximo 72 bytes")
    with Session(engine) as db:
        user = db.scalar(select(User).where(func.lower(User.username) == username.strip().lower()))
        if user is None:
            raise DataError(f"Usuário '{username}' não encontrado")
        user.password_hash = hash_password(password)
        db.commit()


def _engine(site: bool) -> Engine:
    if not site:
        return make_engine(settings.database_url)
    url = dotenv_values(HERE / ".env.site").get("DATABASE_URL")
    if not url:
        raise DataError("Crie o arquivo backend\\.env.site com a linha DATABASE_URL=<endereço do banco no Neon>")
    return make_engine(normalize_database_url(url))


def main() -> int:
    parser = argparse.ArgumentParser(description="Backup e manutenção dos dados do Life Game")
    commands = parser.add_subparsers(dest="command", required=True)
    backup = commands.add_parser("backup", help="baixa uma cópia de todos os dados")
    restore = commands.add_parser("restaurar", help="restaura um backup num banco vazio")
    restore.add_argument("arquivo", type=Path)
    password = commands.add_parser("redefinir-senha", help="define uma senha nova para um usuário")
    password.add_argument("usuario")
    for command in (backup, restore, password):
        command.add_argument("--site", action="store_true", help="usa o banco do site (.env.site)")
    args = parser.parse_args()
    try:
        engine = _engine(args.site)
        if args.command == "backup":
            file = save_backup(engine, HERE / "backups")
            print(f"Backup salvo em {file} ({file.stat().st_size / 1024:.0f} KB)")
        elif args.command == "restaurar":
            counts = restore_backup(engine, args.arquivo)
            print("Restaurado:", ", ".join(f"{name} {n}" for name, n in counts.items()))
        else:
            first = getpass.getpass("Senha nova: ")
            if first != getpass.getpass("Repita a senha: "):
                raise DataError("As senhas não são iguais")
            reset_password(engine, args.usuario, first)
            print("Senha redefinida.")
    except DataError as exc:
        print(f"[ERRO] {exc}")
        return 1
    except SQLAlchemyError as exc:
        print(f"[ERRO] Falha no banco de dados: {getattr(exc, 'orig', None) or type(exc).__name__}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
