from uuid import uuid4

import pytest
from sqlalchemy import select

from app.core.security import create_access_token
from app.models.favorite import FavoriteCurrency, FavoritePair
from app.models.user_create import User

ROOT = "/favorites"
USD = ROOT + "/currencies/USD"
PAIR = ROOT + "/pairs/USD/RUB"
EMPTY = {"currencies": [], "pairs": []}


def favorites(client, headers):
    response = client.get(ROOT, headers=headers)
    assert response.status_code == 200
    assert "no-store" in response.headers["cache-control"]
    return response.json()


@pytest.mark.critical
def test_favorites_lifecycle(client, signed_in, usd_quotes, db_session):
    uid, headers, _ = signed_in
    assert favorites(client, headers) == EMPTY

    for path in [USD.lower(), USD, PAIR, PAIR.lower()]:
        result = client.put(path, headers=headers)
        assert result.status_code == 204
        assert result.content == b""

    expected = {
        "currencies": ["USD"],
        "pairs": [{"from_currency": "USD", "to_currency": "RUB"}],
    }
    assert favorites(client, headers) == expected
    assert db_session.scalars(select(FavoriteCurrency.code).filter_by(user_id=uid)).all() == ["USD"]
    assert db_session.execute(
        select(FavoritePair.from_currency, FavoritePair.to_currency).filter_by(user_id=uid)
    ).all() == [("USD", "RUB")]

    for path in [USD, USD.lower()]:
        assert client.delete(path, headers=headers).status_code == 204
    assert favorites(client, headers) == {**expected, "currencies": []}
    for path in [PAIR.lower(), PAIR]:
        assert client.delete(path, headers=headers).status_code == 204
    assert favorites(client, headers) == EMPTY


@pytest.mark.critical
def test_pairs_are_directional(client, signed_in, usd_quotes):
    _, headers, _ = signed_in
    reverse = ROOT + "/pairs/RUB/USD"
    for path in [PAIR, reverse]:
        assert client.put(path, headers=headers).status_code == 204
    expected = [
        {"from_currency": "RUB", "to_currency": "USD"},
        {"from_currency": "USD", "to_currency": "RUB"},
    ]
    assert favorites(client, headers) == {"currencies": [], "pairs": expected}
    assert client.delete(PAIR, headers=headers).status_code == 204
    assert favorites(client, headers)["pairs"] == expected[:1]


@pytest.mark.critical
def test_favorites_belong_to_token_owner(client, signed_in, usd_quotes, db_session):
    uid, alice, _ = signed_in
    other = User(email=f"{uuid4()}@example.org", hashed_password="unused")
    db_session.add(other)
    db_session.commit()
    bob = {"Authorization": f"Bearer {create_access_token(other.email)}"}
    for path in [USD, PAIR]:
        assert client.put(path, headers=alice).status_code == 204
    saved = favorites(client, alice)
    assert saved["currencies"] and saved["pairs"]
    assert favorites(client, bob) == EMPTY
    for path in [USD, PAIR]:
        assert client.put(path, headers=bob).status_code == 204
    assert favorites(client, bob) == saved
    for path in [USD, PAIR]:
        assert client.delete(f"{path}?user_id={uid}", headers=bob).status_code == 204
    assert favorites(client, bob) == EMPTY
    assert favorites(client, alice) == saved


@pytest.mark.critical
@pytest.mark.parametrize(
    "method, path",
    [
        ("GET", ROOT),
        ("PUT", USD),
        ("DELETE", USD),
        ("PUT", PAIR),
        ("DELETE", PAIR),
    ],
)
def test_favorites_require_login(client, method, path):
    assert client.request(method, path).status_code == 401


@pytest.mark.critical
def test_favorites_refuse_refresh_and_inactive_user(client, signed_in, usd_quotes, db_session):
    uid, headers, refresh = signed_in
    bad = {"Authorization": "Bearer " + refresh["refresh_token"]}
    assert client.put(USD, headers=bad).status_code == 401
    db_session.get(User, uid).is_active = False
    db_session.commit()
    assert client.put(PAIR, headers=headers).status_code == 403
    assert client.get(ROOT, headers=headers).status_code == 403


@pytest.mark.major
@pytest.mark.parametrize(
    "path, status",
    [
        ("currencies/AB", 422),
        ("currencies/123", 422),
        ("currencies/ZZZ", 404),
        ("pairs/ZZZ/USD", 404),
        ("pairs/USD/ZZZ", 404),
        ("pairs/USD/US1", 422),
        ("pairs/usd/USD", 422),
    ],
)
def test_invalid_favorite_does_not_change_list(client, signed_in, usd_quotes, path, status):
    _, headers, _ = signed_in
    assert client.put(ROOT + "/" + path, headers=headers).status_code == status
    assert favorites(client, headers) == EMPTY


@pytest.mark.major
def test_currencies_are_sorted_and_independent_of_pair(client, signed_in, usd_quotes):
    _, headers, _ = signed_in
    for path in [USD, ROOT + "/currencies/eUr", PAIR]:
        assert client.put(path, headers=headers).status_code == 204
    assert client.delete(PAIR, headers=headers).status_code == 204
    assert favorites(client, headers) == {"currencies": ["EUR", "USD"], "pairs": []}
