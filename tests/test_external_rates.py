from decimal import Decimal

import httpx
import pytest

from app.services import external_rates
from app.services.external_rates import fetch_rates_from_api


class _FakeResponse:
    def __init__(self, payload: dict, status_code: int = 200):
        self._payload = payload
        self.status_code = status_code

    def raise_for_status(self):
        if self.status_code >= 400:
            raise httpx.HTTPStatusError(
                "error", request=httpx.Request("GET", "http://test"), response=self
            )

    def json(self):
        return self._payload


def test_fetch_rates_success(monkeypatch):
    payload = {
        "result": "success",
        "base_code": "USD",
        "rates": {"USD": 1, "EUR": 0.93, "RUB": 83.5},
    }
    monkeypatch.setattr(external_rates.httpx, "get", lambda url, timeout: _FakeResponse(payload))

    rates = fetch_rates_from_api("USD")

    assert rates["EUR"] == Decimal("0.93")
    assert rates["RUB"] == Decimal("83.5")
    assert isinstance(rates["EUR"], Decimal)


def test_fetch_rates_api_error(monkeypatch):
    payload = {"result": "error", "error-type": "unsupported-code"}
    monkeypatch.setattr(external_rates.httpx, "get", lambda url, timeout: _FakeResponse(payload))

    with pytest.raises(ValueError):
        fetch_rates_from_api("XXX")


def test_fetch_rates_http_error(monkeypatch):
    monkeypatch.setattr(
        external_rates.httpx,
        "get",
        lambda url, timeout: _FakeResponse({}, status_code=500),
    )

    with pytest.raises(httpx.HTTPStatusError):
        fetch_rates_from_api("USD")
