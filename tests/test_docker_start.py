from datetime import datetime
from decimal import Decimal
from unittest.mock import Mock

import httpx
import pytest

from app.models.exchange_rate import ExchangeRate
from app.services.convert import convert
from scripts import start


@pytest.mark.major
def test_key_survives_restart(tmp_path, monkeypatch):
    path = tmp_path / "jwt"
    monkeypatch.delenv("JWT_SECRET", raising=False)
    start.prepare_key(path)
    key = start.os.environ["JWT_SECRET"]
    assert len(key) == 64
    monkeypatch.delenv("JWT_SECRET")
    start.prepare_key(path)
    assert start.os.environ["JWT_SECRET"] == key


@pytest.mark.major
def test_user_supplied_key(tmp_path, monkeypatch):
    monkeypatch.setenv("JWT_SECRET", "a" * 64)
    start.prepare_key(tmp_path / "jwt")
    assert start.os.environ["JWT_SECRET"] == "a" * 64
    assert not (tmp_path / "jwt").exists()


@pytest.mark.major
def test_bootstrap_once(db_session, monkeypatch):
    def provider(base):
        assert base == "USD"
        return {"RUB": Decimal("81")}

    monkeypatch.setattr(start, "fetch_rates_from_api", provider)
    start.initialize_rates(db_session)
    monkeypatch.setattr(start, "fetch_rates_from_api", Mock(side_effect=AssertionError))
    start.initialize_rates(db_session)
    assert db_session.query(ExchangeRate).count() == 1
    assert convert(db_session, "USD", "RUB", Decimal("2"))["converted_amount"] == 162


@pytest.mark.major
def test_provider_unavailable(db_session, monkeypatch):
    def offline(base):
        raise httpx.ConnectError("offline")

    monkeypatch.setattr(start, "fetch_rates_from_api", offline)
    start.initialize_rates(db_session)
    rows = db_session.query(ExchangeRate).all()
    assert len(rows) == 6
    assert {row.fetched_at for row in rows} == {datetime(2026, 12, 23, 0, 2, 31)}
    assert convert(db_session, "USD", "KZT", Decimal("1"))["converted_amount"] == Decimal("463.54")
