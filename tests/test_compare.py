import pytest

from app.models.currency import Currency


@pytest.fixture()
def example(db_session):
    db_session.add_all([Currency(code=c, name=c) for c in ("USD", "RUB")])
    db_session.commit()
    return {
        "from_currency": "usd",
        "to_currency": "RUB",
        "amount": "100.00",
        "offers": [
            {"name": "A", "rate": "92", "fixed_fee": "300"},
            {"name": "B", "rate": "90"},
        ],
    }


@pytest.mark.critical
@pytest.mark.parametrize(
    "amount, expected",
    [
        ("100", [("B", "9000.00", "0.00"), ("A", "8900.00", "100.00")]),
        ("150", [("A", "13500.00", "0.00"), ("B", "13500.00", "0.00")]),
        ("200", [("A", "18100.00", "0.00"), ("B", "18000.00", "100.00")]),
    ],
)
def test_compare_by_payout(client, example, amount, expected):
    example["amount"] = amount
    response = client.post("/offers/compare", json=example)
    assert response.status_code == 200
    result = response.json()
    assert (result["from_currency"], result["to_currency"]) == ("USD", "RUB")
    assert [(r["name"], r["received"], r["gap"]) for r in result["offers"]] == expected


@pytest.mark.critical
def test_both_fees_and_half_cent(client, example):
    example["amount"] = "1"
    example["offers"] = [
        {"name": "A", "rate": "90.50", "fee_percent": "1", "fixed_fee": "5"},
        {"name": "B", "rate": "84.60"},
    ]
    result = client.post("/offers/compare", json=example)
    assert result.status_code == 200
    assert result.json()["offers"] == [
        {"name": "A", "received": "84.60", "gap": "0.00"},
        {"name": "B", "received": "84.60", "gap": "0.00"},
    ]


@pytest.mark.major
def test_unknown_currency(client, example):
    example["to_currency"] = "ZZZ"
    response = client.post("/offers/compare", json=example)
    assert response.status_code == 404
    assert "ZZZ" in response.json()["detail"]


@pytest.mark.major
@pytest.mark.parametrize(
    "change",
    [
        {"rate": "0"},
        {"rate": "-1"},
        {"fixed_fee": "-1"},
        {"fee_percent": "100"},
        {"fee_percent": "-1"},
        {"name": "  "},
        {"name": " b "},
        {"fee_precent": "1"},
        {"fixed_fee": "9200"},
        {"rate": "NaN"},
    ],
)
def test_invalid_offer(client, example, change):
    example["offers"][0].update(change)
    assert client.post("/offers/compare", json=example).status_code == 422


@pytest.mark.major
@pytest.mark.parametrize(
    "change",
    [
        {"amount": "0"},
        {"amount": "0.001"},
        {"to_currency": "USD"},
        {"offers": [{"name": "A", "rate": "1"}]},
    ],
)
def test_invalid_comparison(client, example, change):
    example.update(change)
    assert client.post("/offers/compare", json=example).status_code == 422
