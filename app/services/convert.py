from decimal import Decimal, ROUND_HALF_UP

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.currency import Currency
from app.models.exchange_rate import ExchangeRate

BASE_CODE = "USD"


def get_latest_rate(db: Session, base_code: str, target_code: str) -> Decimal:
    base = db.query(Currency).filter_by(code=base_code.upper()).one()
    target = db.query(Currency).filter_by(code=target_code.upper()).one()

    rate = (
        db.query(ExchangeRate)
        .filter_by(base_currency_id=base.id, target_currency_id=target.id)
        .order_by(ExchangeRate.fetched_at.desc(), ExchangeRate.id.desc())
        .first()
    )
    if rate is None:
        raise ValueError(f"No rate for {base_code}->{target_code}")
    return rate.rate


def get_cross_rate(db: Session, from_code: str, to_code: str) -> Decimal:
    from_code = from_code.upper()
    to_code = to_code.upper()

    if from_code == to_code:
        return Decimal("1")

    if from_code == BASE_CODE:
        return get_latest_rate(db, BASE_CODE, to_code)
    if to_code == BASE_CODE:
        return Decimal("1") / get_latest_rate(db, BASE_CODE, from_code)

    usd_to_from = get_latest_rate(db, BASE_CODE, from_code)
    usd_to_to = get_latest_rate(db, BASE_CODE, to_code)
    return usd_to_to / usd_to_from


def convert(db: Session, from_code: str, to_code: str, amount: Decimal) -> dict:
    if amount <= 0:
        raise ValueError("amount must be positive")

    rate = get_cross_rate(db, from_code, to_code)
    raw_amount = amount * rate
    converted = raw_amount.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

    return {
        "from_currency": from_code.upper(),
        "to_currency": to_code.upper(),
        "amount": amount,
        "rate": rate,
        "converted_amount": converted,
        }