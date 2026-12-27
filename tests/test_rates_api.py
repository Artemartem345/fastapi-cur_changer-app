from datetime import datetime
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

    t1 = datetime(2026, 1, 1, 10, 0, 0)
    t2 = datetime(2026, 1, 2, 10, 0, 0)

    db_session.add_all(
        [
            ExchangeRate(
                base_currency_id=usd.id,
                target_currency_id=eur.id,
                rate=Decimal("0.90"),
                fetched_at=t1,
            ),
            ExchangeRate(
                base_currency_id=usd.id,
                target_currency_id=rub.id,
                rate=Decimal("80.00"),
                fetched_at=t1,
            ),
            ExchangeRate(
                base_currency_id=usd.id,
                target_currency_id=eur.id,
                rate=Decimal("0.95"),
                fetched_at=t2,
            ),
            ExchangeRate(
                base_currency_id=usd.id,
                target_currency_id=rub.id,
                rate=Decimal("85.00"),
                fetched_at=t2,
            ),
        ]
    )
    db_session.commit()
    return db_session


@pytest.mark.critical
def test_latest_rates_returns_only_last_snapshot(client, seeded):
    resp = client.get("/rates")
    assert resp.status_code == 200
    data = resp.json()
    assert len(data) == 2
    by_target = {r["target_code"]: Decimal(r["rate"]) for r in data}
    assert by_target["EUR"] == Decimal("0.95")
    assert by_target["RUB"] == Decimal("85.00")


@pytest.mark.major
def test_latest_rates_filter_target(client, seeded):
    resp = client.get("/rates", params={"base": "USD", "target": "EUR"})
    assert resp.status_code == 200
    data = resp.json()
    assert len(data) == 1
    assert data[0]["target_code"] == "EUR"
    assert Decimal(data[0]["rate"]) == Decimal("0.95")


@pytest.mark.major
def test_rates_history_returns_both_snapshots(client, seeded):
    resp = client.get("/rates/history", params={"base": "USD", "target": "EUR", "limit": 10})
    assert resp.status_code == 200
    data = resp.json()
    assert len(data) == 2
    assert [Decimal(r["rate"]) for r in data] == [Decimal("0.95"), Decimal("0.90")]


@pytest.mark.major
def test_rates_unknown_base_404(client, seeded):
    resp = client.get("/rates", params={"base": "XXX"})
    assert resp.status_code == 404


@pytest.mark.major
def test_rate_history_unknown_target(client, seeded):
    response = client.get("/rates/history", params={"base": "USD", "target": "XXX"})
    assert response.status_code == 404
    assert response.json()["detail"] == "Unknown currency"
