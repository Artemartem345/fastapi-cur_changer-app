from decimal import ROUND_HALF_UP, Decimal, localcontext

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


def _rate_parts(db: Session, from_code: str, to_code: str) -> tuple[Decimal, Decimal]:
    """Return the target and source quotes per USD before any division."""
    from_code = from_code.upper()
    to_code = to_code.upper()
    one = Decimal("1")

    if from_code == to_code:
        if db.query(Currency.id).filter_by(code=from_code).first() is None:
            raise ValueError(f"Unknown currency: {from_code}")
        return one, one

    source = one if from_code == BASE_CODE else get_latest_rate(db, BASE_CODE, from_code)
    target = one if to_code == BASE_CODE else get_latest_rate(db, BASE_CODE, to_code)
    return target, source


def get_cross_rate(db: Session, from_code: str, to_code: str) -> Decimal:
    target, source = _rate_parts(db, from_code, to_code)
    return target / source


def convert(db: Session, from_code: str, to_code: str, amount: Decimal) -> dict:
    if amount <= 0:
        raise ValueError("amount must be positive")

    target, source = _rate_parts(db, from_code, to_code)
    rate = target / source  # For display only; the quotient can be repeating.
    with localcontext() as ctx:
        # Allow for both NUMERIC(20, 10) quotes and guard digits before cent rounding.
        ctx.prec = max(ctx.prec, len(amount.as_tuple().digits) + 2 * 20 + 4)
        raw_amount = amount * target / source
        converted = raw_amount.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

    return {
        "from_currency": from_code.upper(),
        "to_currency": to_code.upper(),
        "amount": amount,
        "rate": rate,
        "converted_amount": converted,
    }
