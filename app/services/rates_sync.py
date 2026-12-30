from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal

from pycountry import currencies as pycountry_currencies
from sqlalchemy.orm import Session

from app.models.currency import Currency
from app.models.exchange_rate import ExchangeRate
from app.models.rate_alert import Alert
from app.services.convert import get_cross_rate
from app.services.external_rates import fetch_rates_from_api


@dataclass
class SyncResult:
    created_currencies: int
    inserted_rates: int
    base_code: str


def _resolve_name(code: str) -> str:
    entry = pycountry_currencies.get(alpha_3=code)
    return entry.name if entry else code


def sync_rates(db: Session, base_code: str = "USD") -> SyncResult:
    base_code = base_code.upper()
    return save_rates(db, base_code, fetch_rates_from_api(base_code))


def check_pending(db, codes):
    rows = db.query(Alert).filter(Alert.hit.is_(None)).order_by(Alert.id).with_for_update()
    cache = {}

    for a in rows:
        pair = a.src, a.dst

        if a.src in codes and a.dst in codes:
            if pair not in cache:
                cache[pair] = get_cross_rate(db, *pair)

            a.check(cache[pair])


def save_rates(
    db: Session, base_code: str, rates: dict[str, Decimal], fetched_at: datetime | None = None
) -> SyncResult:

    existing = {c.code: c for c in db.query(Currency).all()}
    created = 0

    if base_code not in existing:
        base_currency = Currency(code=base_code, name=_resolve_name(base_code))
        db.add(base_currency)
        existing[base_code] = base_currency
        created += 1

    for code in rates:
        if code not in existing:
            currency = Currency(code=code, name=_resolve_name(code))
            db.add(currency)
            existing[code] = currency
            created += 1

    db.flush()  # получаем id для новых валют без коммита

    base_id = existing[base_code].id
    inserted = 0
    for code, rate in rates.items():
        if code == base_code:
            continue
        db.add(
            ExchangeRate(
                base_currency_id=base_id,
                target_currency_id=existing[code].id,
                rate=rate,
                fetched_at=fetched_at,
            )
        )
        inserted += 1

    if base_code == "USD" and inserted:
        db.flush()
        check_pending(db, set(rates) | {"USD"})
    db.commit()
    return SyncResult(created_currencies=created, inserted_rates=inserted, base_code=base_code)
