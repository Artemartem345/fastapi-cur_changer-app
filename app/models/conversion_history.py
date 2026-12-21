from datetime import datetime
from decimal import Decimal
from uuid import UUID

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Numeric,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class ConversionHistory(Base):
    __tablename__ = "conversion_history"
    __table_args__ = (
        UniqueConstraint("user_id", "idempotency_key", name="uq_history_user_key"),
        Index("ix_history_user_time", "user_id", "created_at", "id"),
        CheckConstraint("amount > 0 AND amount < 'Infinity'::numeric", name="ck_history_amount"),
        CheckConstraint("rate > 0 AND rate < 'Infinity'::numeric", name="ck_history_rate"),
        CheckConstraint(
            "converted_amount >= 0 AND converted_amount < 'Infinity'::numeric",
            name="ck_history_result",
        ),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    from_currency_id: Mapped[int] = mapped_column(ForeignKey("currencies.id"))
    to_currency_id: Mapped[int] = mapped_column(ForeignKey("currencies.id"))
    # Preserve the request and the original API response without rounding a second time.
    amount: Mapped[Decimal] = mapped_column(Numeric)
    rate: Mapped[Decimal] = mapped_column(Numeric)
    converted_amount: Mapped[Decimal] = mapped_column(Numeric)
    idempotency_key: Mapped[UUID]
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
