from decimal import Decimal

import httpx
import pytest

from app.services import external_rates
from app.services.external_rates import fetch_rates_from_api


def _response(payload: dict, status_code: int = 200):
    request = httpx.Request("GET", "https://example.invalid/USD")
    return httpx.Response(status_code, json=payload, request=request)


@pytest.mark.major
def test_fetch_rates_success(monkeypatch):
    payload = {
        "result": "success",
        "base_code": "USD",
        "rates": {"USD": 1, "EUR": 0.93, "RUB": 83.5},
    }
    monkeypatch.setattr(external_rates.httpx, "get", lambda url, timeout: _response(payload))

    rates = fetch_rates_from_api("USD")

    assert rates["EUR"] == Decimal("0.93")
    assert rates["RUB"] == Decimal("83.5")
    assert isinstance(rates["EUR"], Decimal)


@pytest.mark.major
def test_fetch_rates_api_error(monkeypatch):
    payload = {"result": "error", "error-type": "unsupported-code"}
    monkeypatch.setattr(external_rates.httpx, "get", lambda url, timeout: _response(payload))

    with pytest.raises(ValueError):
        fetch_rates_from_api("XXX")


@pytest.mark.major
def test_fetch_rates_http_error(monkeypatch):
    monkeypatch.setattr(
        external_rates.httpx,
        "get",
        lambda url, timeout: _response({}, status_code=500),
    )

    with pytest.raises(httpx.HTTPStatusError):
        fetch_rates_from_api("USD")
