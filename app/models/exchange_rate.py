from datetime import datetime
from decimal import Decimal

from sqlalchemy import ForeignKey, Index, Numeric, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class ExchangeRate(Base):
    __tablename__ = "exchange_rates"
    __table_args__ = (
        Index(
            "ix_exchange_rates_pair_fetched", "base_currency_id", "target_currency_id", "fetched_at"
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    base_currency_id: Mapped[int] = mapped_column(ForeignKey("currencies.id"), index=True)
    target_currency_id: Mapped[int] = mapped_column(ForeignKey("currencies.id"), index=True)
    rate: Mapped[Decimal] = mapped_column(Numeric(20, 10))
    fetched_at: Mapped[datetime] = mapped_column(server_default=func.now(), index=True)
