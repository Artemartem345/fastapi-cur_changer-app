import pytest

from app.models.currency import Currency


@pytest.mark.major
def test_currencies_empty(client):
    response = client.get("/currencies")
    assert response.status_code == 200
    assert response.json() == []


@pytest.mark.major
def test_currencies_returns_seeded(client, db_session):
    db_session.add_all(
        [
            Currency(code="USD", name="US Dollar"),
            Currency(code="EUR", name="Euro"),
        ]
    )
    db_session.commit()

    response = client.get("/currencies")
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 2
    assert [c["code"] for c in data] == ["EUR", "USD"]
    assert data[0]["name"] == "Euro"
