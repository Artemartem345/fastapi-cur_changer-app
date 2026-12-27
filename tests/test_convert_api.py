from decimal import Decimal

import pytest

from app.models.currency import Currency
from app.models.exchange_rate import ExchangeRate


@pytest.fixture()
def seeded(db_session):
    usd = Currency(code="USD", name="US Dollar")
    eur = Currency(code="EUR", name="Euro")
    rub = Currency(code="RUB", name="Russian Ruble")
    db_session.add_all([usd, eur, rub])
    db_session.flush()
    db_session.add_all(
        [
            ExchangeRate(base_currency_id=usd.id, target_currency_id=eur.id, rate=Decimal("0.90")),
            ExchangeRate(base_currency_id=usd.id, target_currency_id=rub.id, rate=Decimal("80.00")),
        ]
    )
    db_session.commit()
    return db_session


@pytest.mark.critical
def test_convert_ok(client, seeded):
    resp = client.post(
        "/convert", json={"from_currency": "USD", "to_currency": "RUB", "amount": "10"}
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["from_currency"] == "USD"
    assert body["to_currency"] == "RUB"
    assert body["rate"] == "80.0000000000"
    assert body["converted_amount"] == "800.00"


@pytest.mark.critical
def test_convert_negative_amount_422(client, seeded):
    resp = client.post(
        "/convert", json={"from_currency": "USD", "to_currency": "RUB", "amount": -5}
    )
    assert resp.status_code == 422


@pytest.mark.critical
def test_convert_unknown_currency_404(client, seeded):
    resp = client.post(
        "/convert", json={"from_currency": "XXX", "to_currency": "RUB", "amount": 10}
    )
    assert resp.status_code == 404
