"""Add per-user currencies and directional pairs."""

import sqlalchemy as sa

from alembic import op

revision = "0c559dc73a48"
down_revision = "0901e3dbb856"
branch_labels = None
depends_on = None


def currency_column(name: str):
    return sa.Column(
        name,
        sa.String(3),
        sa.ForeignKey("currencies.code", ondelete="CASCADE", onupdate="CASCADE"),
        primary_key=True,
    )


def upgrade() -> None:
    op.create_table(
        "favorite_currencies",
        sa.Column(
            "user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
        ),
        currency_column("code"),
    )
    op.create_table(
        "favorite_pairs",
        sa.Column(
            "user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
        ),
        currency_column("from_currency"),
        currency_column("to_currency"),
        sa.CheckConstraint("from_currency <> to_currency", name="ck_favorite_pair_distinct"),
    )


def downgrade() -> None:
    op.drop_table("favorite_pairs")
    op.drop_table("favorite_currencies")
