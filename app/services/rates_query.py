from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models.currency import Currency
from app.models.exchange_rate import ExchangeRate


def get_latest_rates(
    db: Session, base_code: str = "USD", target_code: str | None = None
) -> list[dict]:
    base_code = base_code.upper()
    base = db.query(Currency).filter_by(code=base_code).first()
    if base is None:
        raise ValueError(f"Unknown base currency: {base_code}")

    latest_fetched = (
        db.query(func.max(ExchangeRate.fetched_at))
        .filter(ExchangeRate.base_currency_id == base.id)
        .scalar()
    )
    if latest_fetched is None:
        return []

    q = (
        db.query(ExchangeRate, Currency)
        .join(Currency, ExchangeRate.target_currency_id == Currency.id)
        .filter(
            ExchangeRate.base_currency_id == base.id,
            ExchangeRate.fetched_at == latest_fetched,
        )
    )
    if target_code:
        q = q.filter(Currency.code == target_code.upper())

    rows = q.order_by(Currency.code).all()
    return [
        {
            "base_code": base_code,
            "target_code": currency.code,
            "rate": rate.rate,
            "fetched_at": rate.fetched_at,
        }
        for rate, currency in rows
    ]


def get_rate_history(db: Session, base_code: str, target_code: str, limit: int = 20) -> list[dict]:
    base = db.query(Currency).filter_by(code=base_code.upper()).first()
    target = db.query(Currency).filter_by(code=target_code.upper()).first()
    if base is None or target is None:
        raise ValueError("Unknown currency")

    rows = (
        db.query(ExchangeRate)
        .filter_by(base_currency_id=base.id, target_currency_id=target.id)
        .order_by(ExchangeRate.fetched_at.desc(), ExchangeRate.id.desc())
        .limit(limit)
        .all()
    )
    return [
        {
            "base_code": base_code.upper(),
            "target_code": target_code.upper(),
            "rate": r.rate,
            "fetched_at": r.fetched_at,
        }
        for r in rows
    ]
