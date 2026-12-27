from decimal import Decimal

import pytest

from app.models.currency import Currency
from app.models.exchange_rate import ExchangeRate
from app.services.convert import convert, get_cross_rate


@pytest.fixture()
def seeded_rates(db_session):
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


@pytest.mark.major
def test_cross_rate_same_currency(seeded_rates):
    assert get_cross_rate(seeded_rates, "USD", "USD") == Decimal("1")


@pytest.mark.major
def test_cross_rate_usd_to_eur(seeded_rates):
    assert get_cross_rate(seeded_rates, "USD", "EUR") == Decimal("0.90")


@pytest.mark.major
def test_cross_rate_eur_to_usd(seeded_rates):
    rate = get_cross_rate(seeded_rates, "EUR", "USD")
    assert rate == Decimal("1") / Decimal("0.90")


@pytest.mark.major
def test_cross_rate_rub_to_eur(seeded_rates):
    # EUR через USD: 0.90 / 80.00
    rate = get_cross_rate(seeded_rates, "RUB", "EUR")
    assert rate == Decimal("0.90") / Decimal("80.00")


@pytest.mark.major
def test_convert_basic(seeded_rates):
    result = convert(seeded_rates, "USD", "RUB", Decimal("10"))
    assert result["converted_amount"] == Decimal("800.00")
    assert result["rate"] == Decimal("80.00")


@pytest.mark.major
def test_convert_rounding(seeded_rates):
    # 1 USD = 80 RUB, 0.01 USD = 0.8 RUB → округление до 0.80
    # 0.015 USD = 1.20 RUB → 1.20
    # проверим копейки: 1/3 USD
    result = convert(seeded_rates, "USD", "RUB", Decimal("0.005"))
    assert result["converted_amount"] == Decimal("0.40")


@pytest.mark.major
def test_convert_negative_amount(seeded_rates):
    with pytest.raises(ValueError):
        convert(seeded_rates, "USD", "RUB", Decimal("-10"))


@pytest.mark.major
def test_convert_zero_amount(seeded_rates):
    with pytest.raises(ValueError):
        convert(seeded_rates, "USD", "RUB", Decimal("0"))
