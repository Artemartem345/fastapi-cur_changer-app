from decimal import Decimal

import pytest

from app.models.currency import Currency
from app.models.exchange_rate import ExchangeRate
from app.services import rates_sync
from app.services.rates_sync import sync_rates


def _fake_rates():
    return {
        "USD": Decimal("1"),
        "EUR": Decimal("0.93"),
        "RUB": Decimal("83.5"),
    }


@pytest.mark.major
def test_sync_creates_currencies_and_rates(db_session, monkeypatch):
    monkeypatch.setattr(rates_sync, "fetch_rates_from_api", lambda base: _fake_rates())

    result = sync_rates(db_session, "USD")

    assert result.created_currencies == 3
    assert result.inserted_rates == 2  # USD→EUR, USD→RUB

    codes = sorted(c.code for c in db_session.query(Currency).all())
    assert codes == ["EUR", "RUB", "USD"]

    rates = db_session.query(ExchangeRate).all()
    assert len(rates) == 2


@pytest.mark.major
def test_sync_idempotent_for_currencies(db_session, monkeypatch):
    monkeypatch.setattr(rates_sync, "fetch_rates_from_api", lambda base: _fake_rates())

    first = sync_rates(db_session, "USD")
    second = sync_rates(db_session, "USD")

    assert first.created_currencies == 3
    assert second.created_currencies == 0  # валюты не дублируются
    assert second.inserted_rates == 2  # история растёт

    assert db_session.query(Currency).count() == 3
    assert db_session.query(ExchangeRate).count() == 4  # 2 снимка × 2 курса
