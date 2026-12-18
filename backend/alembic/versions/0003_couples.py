"""couples: parceria, convites, marcas e créditos

Revision ID: 0003
Revises: 0002
Create Date: 2026-12-17

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "0003"
down_revision: Union[str, Sequence[str], None] = "0002"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "couple_invites",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("from_user_id", sa.Integer(), nullable=False),
        sa.Column("to_user_id", sa.Integer(), nullable=False),
        sa.Column("status", sa.String(length=10), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["from_user_id"], ["users.id"]),
        sa.ForeignKeyConstraint(["to_user_id"], ["users.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_couple_invites_from_user_id"), "couple_invites", ["from_user_id"])
    op.create_index(op.f("ix_couple_invites_to_user_id"), "couple_invites", ["to_user_id"])

    op.create_table(
        "couples",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("user_a_id", sa.Integer(), nullable=False),
        sa.Column("user_b_id", sa.Integer(), nullable=False),
        sa.Column("attribute_id", sa.Integer(), nullable=False),
        sa.Column("last_decay_date", sa.Date(), nullable=True),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("ended_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["user_a_id"], ["users.id"]),
        sa.ForeignKeyConstraint(["user_b_id"], ["users.id"]),
        sa.ForeignKeyConstraint(["attribute_id"], ["attributes.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_couples_user_a_id"), "couples", ["user_a_id"])
    op.create_index(op.f("ix_couples_user_b_id"), "couples", ["user_b_id"])

    op.create_table(
        "task_marks",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("task_id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("date", sa.Date(), nullable=False),
        sa.ForeignKeyConstraint(["task_id"], ["tasks.id"]),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("task_id", "user_id", "date", name="uq_mark_task_user_date"),
    )
    op.create_index(op.f("ix_task_marks_task_id"), "task_marks", ["task_id"])
    op.create_index(op.f("ix_task_marks_user_id"), "task_marks", ["user_id"])

    op.create_table(
        "completion_credits",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("completion_id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("date", sa.Date(), nullable=False),
        sa.ForeignKeyConstraint(["completion_id"], ["task_completions.id"]),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("completion_id", "user_id", name="uq_credit_completion_user"),
    )
    op.create_index(op.f("ix_completion_credits_completion_id"), "completion_credits", ["completion_id"])
    op.create_index(op.f("ix_completion_credits_user_id"), "completion_credits", ["user_id"])
    op.create_index(op.f("ix_completion_credits_date"), "completion_credits", ["date"])

    # batch: o SQLite não altera colunas/chaves sem recriar a tabela.
    with op.batch_alter_table("tasks") as batch:
        batch.add_column(sa.Column("mode", sa.String(length=10), nullable=False, server_default="self"))
        batch.add_column(sa.Column("assignee_id", sa.Integer(), nullable=True))
        batch.add_column(sa.Column("due_time", sa.String(length=5), nullable=True))
        batch.create_foreign_key("fk_tasks_assignee_id_users", "users", ["assignee_id"], ["id"])

    # Toda conclusão antiga conta para a sequência de quem a fez.
    op.execute(
        "INSERT INTO completion_credits (completion_id, user_id, date) "
        "SELECT id, user_id, date FROM task_completions"
    )


def downgrade() -> None:
    with op.batch_alter_table("tasks") as batch:
        batch.drop_constraint("fk_tasks_assignee_id_users", type_="foreignkey")
        batch.drop_column("due_time")
        batch.drop_column("assignee_id")
        batch.drop_column("mode")
    op.drop_index(op.f("ix_completion_credits_date"), table_name="completion_credits")
    op.drop_index(op.f("ix_completion_credits_user_id"), table_name="completion_credits")
    op.drop_index(op.f("ix_completion_credits_completion_id"), table_name="completion_credits")
    op.drop_table("completion_credits")
    op.drop_index(op.f("ix_task_marks_user_id"), table_name="task_marks")
    op.drop_index(op.f("ix_task_marks_task_id"), table_name="task_marks")
    op.drop_table("task_marks")
    op.drop_index(op.f("ix_couples_user_b_id"), table_name="couples")
    op.drop_index(op.f("ix_couples_user_a_id"), table_name="couples")
    op.drop_table("couples")
    op.drop_index(op.f("ix_couple_invites_to_user_id"), table_name="couple_invites")
    op.drop_index(op.f("ix_couple_invites_from_user_id"), table_name="couple_invites")
    op.drop_table("couple_invites")
