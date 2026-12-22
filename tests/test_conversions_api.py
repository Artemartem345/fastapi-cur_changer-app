from decimal import Decimal
from uuid import uuid4

import pytest
from sqlalchemy import func, select

from app.core.security import create_access_token
from app.models.conversion_history import ConversionHistory as H
from app.models.currency import Currency
from app.models.exchange_rate import ExchangeRate
from app.models.user_create import User

URL = "/conversions"

BODY = {
    "from_currency": "usd",
    "to_currency": "RUB",
    "amount": "100.00",
}


@pytest.fixture
def accounts(db_session):
    users = [User(email=f"{uuid4()}@example.org", hashed_password="disabled") for _ in range(2)]

    usd, rub = [Currency(code=c, name=c) for c in ("USD", "RUB")]

    db_session.add_all([*users, usd, rub])
    db_session.flush()

    rate = ExchangeRate(
        base_currency_id=usd.id,
        target_currency_id=rub.id,
        rate=Decimal("90"),
    )

    db_session.add(rate)

    key = str(uuid4())

    headers = [
        {
            "Authorization": f"Bearer {create_access_token(u.email)}",
            "Idempotency-Key": key,
        }
        for u in users
    ]

    db_session.commit()

    return headers[0], headers[1]


def test_replay_and_rate_change(client, accounts, db_session):
    a, _ = accounts

    first = client.post(URL, headers=a, json=BODY)

    assert first.status_code == 201
    assert first.json()["converted_amount"] == "9000.00"

    db_session.scalar(select(ExchangeRate)).rate = Decimal("95")
    db_session.commit()

    again = client.post(URL, headers=a, json=BODY)

    assert again.status_code == 200
    assert again.json() == first.json()

    assert client.get(URL, headers=a).json() == [first.json()]

    changed = client.post(
        URL,
        headers=a,
        json={**BODY, "amount": "200"},
    )

    assert changed.status_code == 409

    assert db_session.scalar(select(func.count()).select_from(H)) == 1

    new = client.post(
        URL,
        headers={**a, "Idempotency-Key": str(uuid4())},
        json=BODY,
    )

    assert new.status_code == 201
    assert new.json()["converted_amount"] == "9500.00"

    assert client.get(
        URL + "?limit=1&offset=1",
        headers=a,
    ).json() == [first.json()]


def test_private_history_and_deletion(client, accounts, db_session):
    a, b = accounts

    first = client.post(URL, headers=a, json=BODY).json()

    item = f"{URL}/{first['id']}"

    assert client.get(URL, headers=b).json() == []
    assert client.get(item, headers=b).status_code == 404
    assert client.delete(item, headers=b).status_code == 404

    assert client.post(URL, headers=b, json=BODY).status_code == 201

    assert client.get(item, headers=a).json() == first

    assert client.delete(item, headers=a).status_code == 204
    assert client.get(item, headers=a).status_code == 404
    assert client.get(URL, headers=a).json() == []

    assert client.post(URL, headers=a, json=BODY).status_code == 410

    assert db_session.get(H, first["id"]).deleted_at is not None

    assert len(client.get(URL, headers=b).json()) == 1


def test_rejected_requests_do_not_save(client, accounts, db_session):
    a, _ = accounts

    assert client.get(URL).status_code in (401, 403)

    assert (
        client.post(
            URL,
            headers={"Authorization": a["Authorization"]},
            json=BODY,
        ).status_code
        == 422
    )

    for change, status in [
        ({"amount": 0}, 422),
        ({"to_currency": "XXX"}, 404),
        ({"user_id": 1}, 422),
    ]:
        assert (
            client.post(
                URL,
                headers=a,
                json={**BODY, **change},
            ).status_code
            == status
        )

    assert client.post("/convert", json=BODY).status_code == 200

    assert db_session.scalar(select(func.count()).select_from(H)) == 0
