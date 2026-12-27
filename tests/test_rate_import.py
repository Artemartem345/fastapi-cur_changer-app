from decimal import Decimal

import httpx
import pytest
from sqlalchemy import text

from app.services import external_rates
from app.services.rates_sync import sync_rates


def supply(monkeypatch, body):
    """Only replace the external HTTP response. Use the real parser, DB and API."""

    def get(url, timeout):
        return httpx.Response(200, json=body, request=httpx.Request("GET", url))

    monkeypatch.setattr(external_rates.httpx, "get", get)


@pytest.mark.critical
def test_bad_snapshot_preserves_last_good_rates(db_session, client, monkeypatch):
    supply(monkeypatch, {"result": "success", "base_code": "USD", "rates": {"USD": 1, "RUB": 90}})
    sync_rates(db_session, "USD")

    # Even a valid EUR quote in this packet must not leak into the DB.
    supply(
        monkeypatch,
        {"result": "success", "base_code": "USD", "rates": {"USD": 1, "EUR": 0.96, "RUB": 0}},
    )
    with pytest.raises(ValueError, match="RUB"):
        sync_rates(db_session, "USD")

    rows = db_session.execute(
        text("""
        SELECT b.code, t.code, r.rate
        FROM exchange_rates r
        JOIN currencies b ON b.id = r.base_currency_id
        JOIN currencies t ON t.id = r.target_currency_id
    """)
    ).all()
    assert rows == [("USD", "RUB", Decimal("90"))]
    assert db_session.scalar(text("SELECT count(*) FROM currencies")) == 2

    response = client.get("/rates", params={"base": "USD", "target": "RUB"})
    assert response.status_code == 200
    assert [Decimal(x["rate"]) for x in response.json()] == [Decimal("90")]
    converted = client.post(
        "/convert", json={"from_currency": "USD", "to_currency": "RUB", "amount": "100"}
    )
    assert converted.status_code == 200
    assert converted.json()["converted_amount"] == "9000.00"

    # A later valid response must still be accepted in the same session.
    supply(monkeypatch, {"result": "success", "base_code": "USD", "rates": {"USD": 1, "RUB": 91}})
    sync_rates(db_session, "USD")
    history = client.get("/rates/history", params={"base": "USD", "target": "RUB"})
    assert history.status_code == 200
    assert [Decimal(row["rate"]) for row in history.json()] == [Decimal("91"), Decimal("90")]


@pytest.mark.major
@pytest.mark.parametrize(
    "rates",
    [
        {},
        {"USD": 1},
        {"USD": 2, "RUB": 90},
        {"RUB": -5},
        {"RUB": None},
        {"RUB": True},
        {"RUB": "NaN"},
        {"RUB": "Infinity"},
        {"RUB": "broken"},
        {"RUB": "0.00000000001"},
        {"RUB": "10000000000"},
        {"RU": 90},
        {"rub": 90, "RUB": 91},
    ],
)
def test_reject_unusable_quotes(monkeypatch, rates):
    supply(monkeypatch, {"result": "success", "base_code": "USD", "rates": rates})
    with pytest.raises(ValueError):
        external_rates.fetch_rates_from_api("USD")


@pytest.mark.major
@pytest.mark.parametrize(
    "body",
    [
        [],
        {"result": "success", "base_code": "USD"},
        {"result": "success", "base_code": "EUR", "rates": {"RUB": 94}},
        {"result": "success", "rates": {"RUB": 94}},
    ],
)
def test_reject_invalid_envelope(monkeypatch, body):
    supply(monkeypatch, body)
    with pytest.raises(ValueError):
        external_rates.fetch_rates_from_api("USD")


@pytest.mark.major
def test_minimum_stored_rate(monkeypatch):
    supply(monkeypatch, {"result": "success", "base_code": "USD", "rates": {"rub": "0.0000000001"}})
    assert external_rates.fetch_rates_from_api("usd") == {"RUB": Decimal("0.0000000001")}
