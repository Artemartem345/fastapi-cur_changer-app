from decimal import Decimal

import pytest

from app.models.currency import Currency
from app.models.exchange_rate import ExchangeRate


@pytest.fixture
def usd_quotes(db_session):
    usd, rub, eur = [Currency(code=code, name=code) for code in ("USD", "RUB", "EUR")]
    db_session.add_all([usd, rub, eur])
    db_session.flush()
    for target, rate in [(rub, "90"), (eur, "1.10")]:
        db_session.add(
            ExchangeRate(base_currency_id=usd.id, target_currency_id=target.id, rate=Decimal(rate))
        )
    db_session.commit()


@pytest.mark.parametrize(
    "src, dst, amount, expected",
    [
        ("RUB", "USD", "4.94", "0.05"),
        ("RUB", "USD", "4.95", "0.06"),  # 4.95 / 90 = 0.055
        ("RUB", "USD", "4.96", "0.06"),
        ("RUB", "USD", "4.05", "0.05"),  # 0.045 distinguishes half-up from half-even
        ("RUB", "EUR", "4.50", "0.06"),  # 4.50 * 1.10 / 90 = 0.055
        ("USD", "EUR", "0.15", "0.17"),
        ("eur", "EUR", "1.00", "1.00"),
    ],
)
def test_converted_cents(client, usd_quotes, src, dst, amount, expected):
    response = client.post(
        "/convert", json={"from_currency": src, "to_currency": dst, "amount": amount}
    )
    assert response.status_code == 200
    assert response.json()["converted_amount"] == expected


def test_missing_identity_currency(client):
    response = client.post(
        "/convert", json={"from_currency": "ZZZ", "to_currency": "ZZZ", "amount": "10"}
    )
    assert response.status_code == 404
