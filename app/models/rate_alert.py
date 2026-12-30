from decimal import Decimal

from sqlalchemy import CheckConstraint, ForeignKey, Index, Numeric, String, Text, text
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base
from app.models.user_create import User


class Alert(Base):
    __tablename__ = "rate_alerts"

    __table_args__ = (
        CheckConstraint("src <> dst AND level > 0 AND side IN ('gte','lte')"),
        Index(
            "uq_pending_rate",
            "user_id",
            "src",
            "dst",
            "side",
            "level",
            unique=True,
            postgresql_where=text("hit IS NULL"),
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey(User.id, ondelete="CASCADE"))
    src: Mapped[str] = mapped_column(String(3))
    dst: Mapped[str] = mapped_column(String(3))
    side: Mapped[str] = mapped_column(String(3))
    level: Mapped[Decimal] = mapped_column(Numeric(20, 10))
    hit: Mapped[str | None] = mapped_column(Text)

    def check(self, rate):
        if self.hit is None and (rate >= self.level if self.side == "gte" else rate <= self.level):
            self.hit = format(rate.normalize(), "f")
