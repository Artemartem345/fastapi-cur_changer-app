from decimal import Decimal

import pytest

from app.services.rates_sync import save_rates

rule = dict(src="USD", dst="RUB", level="95", side="gte")


@pytest.mark.critical
@pytest.mark.parametrize(
    "side,limit,after",
    [("gte", "95", "96"), ("lte", "85", "84")],
)
def test_alert(client, db_session, signed_in, usd_quotes, side, limit, after):
    h = signed_in[1]
    p = dict(rule, side=side, level=limit)

    r = client.post("/alerts", json=p, headers=h)

    assert r.status_code == 201
    assert r.json()["preview"] is None
    assert client.post("/alerts", json=p, headers=h).status_code == 409

    save_rates(db_session, "USD", {"RUB": Decimal(limit)})

    (row,) = client.get("/alerts", headers=h).json()

    assert f"= {limit} RUB" in row["preview"]["body"]

    save_rates(db_session, "USD", {"RUB": Decimal(after)})

    assert client.get("/alerts", headers=h).json() == [row]

    assert client.delete(f"/alerts/{row['id']}", headers=h).status_code == 204
    assert client.get("/alerts", headers=h).json() == []


@pytest.mark.critical
def test_alert_access(client, signed_in, usd_quotes):
    h = signed_in[1]

    assert client.get("/alerts").status_code == 401

    for bad in (dict(level="0"), dict(side="up"), dict(dst="USD"), dict(user_id=5)):
        assert client.post("/alerts", json=rule | bad, headers=h).status_code == 422

    assert client.post("/alerts", json=rule | dict(dst="XXX"), headers=h).status_code == 404

    r = client.post("/alerts", json=rule | dict(level="90"), headers=h).json()

    assert r["preview"]["to"].endswith("@example.org")

    data = dict(email="other@example.test", password="testing123")

    assert client.post("/auth/register", json=data).status_code == 201

    auth = client.post("/auth/login", json=data).json()
    other = {"Authorization": "Bearer " + auth["access_token"]}

    assert client.get("/alerts", headers=other).json() == []
    assert client.delete(f"/alerts/{r['id']}", headers=other).status_code == 404
