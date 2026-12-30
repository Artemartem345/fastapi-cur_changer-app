from sqlalchemy import CheckConstraint, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


def currency_key():
    return mapped_column(
        ForeignKey("currencies.code", ondelete="CASCADE", onupdate="CASCADE"), primary_key=True
    )


class FavoriteCurrency(Base):
    __tablename__ = "favorite_currencies"

    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
    )
    code: Mapped[str] = currency_key()


class FavoritePair(Base):
    __tablename__ = "favorite_pairs"
    __table_args__ = (
        CheckConstraint("from_currency <> to_currency", name="ck_favorite_pair_distinct"),
    )

    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
    )
    from_currency: Mapped[str] = currency_key()
    to_currency: Mapped[str] = currency_key()
