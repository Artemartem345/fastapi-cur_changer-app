import pytest


@pytest.mark.critical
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


@pytest.mark.critical
def test_missing_identity_currency(client):
    response = client.post(
        "/convert", json={"from_currency": "ZZZ", "to_currency": "ZZZ", "amount": "10"}
    )
    assert response.status_code == 404
