"""tasks.created_on: dia (no fuso do usuário) em que a tarefa foi criada

Revision ID: 0004
Revises: 0003
Create Date: 2026-12-17

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "0004"
down_revision: Union[str, Sequence[str], None] = "0003"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Nulo nas tarefas antigas: a data de criação não é conhecida.
    with op.batch_alter_table("tasks") as batch:
        batch.add_column(sa.Column("created_on", sa.Date(), nullable=True))


def downgrade() -> None:
    with op.batch_alter_table("tasks") as batch:
        batch.drop_column("created_on")
