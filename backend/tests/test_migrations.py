from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, text

from app.config import settings

ALEMBIC_DIR = Path(__file__).resolve().parents[1] / "alembic"


def _config() -> Config:
    # Sem arquivo .ini: evita que o fileConfig reconfigure o logging dos testes.
    cfg = Config()
    cfg.set_main_option("script_location", str(ALEMBIC_DIR))
    return cfg


def test_0003_backfills_credits_and_mode(tmp_path, monkeypatch):
    url = f"sqlite:///{(tmp_path / 'm.db').as_posix()}"
    monkeypatch.setattr(settings, "database_url", url)
    cfg = _config()
    command.upgrade(cfg, "0002")

    engine = create_engine(url)
    with engine.begin() as conn:
        conn.execute(text(
            "INSERT INTO users (id, username, password_hash, display_name, theme, timezone, created_at) "
            "VALUES (1, 'joao', 'x', 'Joao', 'dark', 'America/Sao_Paulo', '2026-12-01 00:00:00')"
        ))
        conn.execute(text(
            "INSERT INTO attributes (id, user_id, name, color, icon, xp_total, level, last_activity_date, "
            "is_default, archived) VALUES (1, 1, 'Mente', '#A855F7', 'BookOpen', 10, 1, '2026-12-10', 1, 0)"
        ))
        conn.execute(text(
            "INSERT INTO tasks (id, user_id, attribute_id, title, xp, recurrence_type, weekdays, archived) "
            "VALUES (1, 1, 1, 'Ler', 10, 'daily', 0, 0)"
        ))
        conn.execute(text(
            "INSERT INTO task_completions (id, task_id, user_id, attribute_id, date, xp_awarded, "
            "prev_activity_date, created_at) VALUES (5, 1, 1, 1, '2026-12-10', 10, '2026-12-09', "
            "'2026-12-10 12:00:00')"
        ))

    command.upgrade(cfg, "head")
    with engine.connect() as conn:
        credits = conn.execute(text("SELECT completion_id, user_id, date FROM completion_credits")).all()
        mode = conn.execute(text("SELECT mode FROM tasks WHERE id = 1")).scalar_one()
        created_on = conn.execute(text("SELECT created_on FROM tasks WHERE id = 1")).scalar_one()
    assert [tuple(map(str, row)) for row in credits] == [("5", "1", "2026-12-10")]
    assert mode == "self"
    assert created_on is None  # tarefas antigas: data de criação desconhecida

    command.downgrade(cfg, "0002")
    engine.dispose()
