"""add scheduling fields and recurring rules

Revision ID: 36bd3d98bac1
Revises: 8331bd2c9b7f
Create Date: 2026-09-16 11:29:25.384431

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = '36bd3d98bac1'
down_revision: Union[str, Sequence[str], None] = '8331bd2c9b7f'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table(
        "recurring_rules",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("duration_minutes", sa.Integer(), nullable=True),
        sa.Column(
            "frequency",
            sa.Enum("daily", "weekly", "monthly", name="recurrence_frequency"),
            nullable=False,
        ),
        sa.Column("weekday", sa.Integer(), nullable=True),
        sa.Column("day_of_month", sa.Integer(), nullable=True),
        sa.Column("hour", sa.Integer(), server_default="9", nullable=False),
        sa.Column("minute", sa.Integer(), server_default="0", nullable=False),
        sa.Column("is_active", sa.Boolean(), server_default="true", nullable=False),
        sa.Column("last_run_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("category_id", sa.Integer(), nullable=True),
        sa.ForeignKeyConstraint(["category_id"], ["categories.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_recurring_rules_category_id"), "recurring_rules", ["category_id"]
    )
    op.create_index(
        op.f("ix_recurring_rules_user_id"), "recurring_rules", ["user_id"]
    )

    # ПЕРЕИМЕНОВАНИЕ, а не удаление: данные в колонке сохраняются
    op.alter_column(
        "tasks",
        "due_date",
        new_column_name="due_at",
        existing_type=sa.DateTime(timezone=True),
    )

    op.add_column("tasks", sa.Column("start_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column("tasks", sa.Column("duration_minutes", sa.Integer(), nullable=True))
    op.add_column("tasks", sa.Column("started_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column("tasks", sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column("tasks", sa.Column("recurring_rule_id", sa.Integer(), nullable=True))

    op.create_index(op.f("ix_tasks_due_at"), "tasks", ["due_at"])
    op.create_index(op.f("ix_tasks_start_at"), "tasks", ["start_at"])
    op.create_index(
        op.f("ix_tasks_recurring_rule_id"), "tasks", ["recurring_rule_id"]
    )
    op.create_foreign_key(
        "fk_tasks_recurring_rule_id",
        "tasks",
        "recurring_rules",
        ["recurring_rule_id"],
        ["id"],
        ondelete="SET NULL",
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_constraint("fk_tasks_recurring_rule_id", "tasks", type_="foreignkey")

    op.drop_index(op.f("ix_tasks_recurring_rule_id"), table_name="tasks")
    op.drop_index(op.f("ix_tasks_start_at"), table_name="tasks")
    op.drop_index(op.f("ix_tasks_due_at"), table_name="tasks")

    op.drop_column("tasks", "recurring_rule_id")
    op.drop_column("tasks", "completed_at")
    op.drop_column("tasks", "started_at")
    op.drop_column("tasks", "duration_minutes")
    op.drop_column("tasks", "start_at")

    op.alter_column(
        "tasks",
        "due_at",
        new_column_name="due_date",
        existing_type=sa.DateTime(timezone=True),
    )

    op.drop_index(op.f("ix_recurring_rules_user_id"), table_name="recurring_rules")
    op.drop_index(op.f("ix_recurring_rules_category_id"), table_name="recurring_rules")
    op.drop_table("recurring_rules")

    sa.Enum(name="recurrence_frequency").drop(op.get_bind(), checkfirst=True)
