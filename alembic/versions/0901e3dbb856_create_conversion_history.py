"""create conversion history

Revision ID: 0901e3dbb856
Revises: 4e863f1798a1
Create Date: 2026-12-21 19:49:38.847367

"""

from typing import Sequence, Union

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "0901e3dbb856"
down_revision: Union[str, Sequence[str], None] = "4e863f1798a1"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table(
        "conversion_history",
        sa.Column("id", sa.BigInteger(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("from_currency_id", sa.Integer(), nullable=False),
        sa.Column("to_currency_id", sa.Integer(), nullable=False),
        sa.Column("amount", sa.Numeric(), nullable=False),
        sa.Column("rate", sa.Numeric(), nullable=False),
        sa.Column("converted_amount", sa.Numeric(), nullable=False),
        sa.Column("idempotency_key", sa.Uuid(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint("amount > 0 AND amount < 'Infinity'::numeric", name="ck_history_amount"),
        sa.CheckConstraint(
            "converted_amount >= 0 AND converted_amount < 'Infinity'::numeric",
            name="ck_history_result",
        ),
        sa.CheckConstraint("rate > 0 AND rate < 'Infinity'::numeric", name="ck_history_rate"),
        sa.ForeignKeyConstraint(
            ["from_currency_id"],
            ["currencies.id"],
        ),
        sa.ForeignKeyConstraint(
            ["to_currency_id"],
            ["currencies.id"],
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("user_id", "idempotency_key", name="uq_history_user_key"),
    )
    op.create_index(
        "ix_history_user_time", "conversion_history", ["user_id", "created_at", "id"], unique=False
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_index("ix_history_user_time", table_name="conversion_history")
    op.drop_table("conversion_history")
