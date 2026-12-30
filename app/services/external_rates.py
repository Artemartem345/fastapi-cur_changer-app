from decimal import ROUND_HALF_UP, Decimal, InvalidOperation

import httpx

BASE_URL = "https://open.er-api.com/v6/latest"
TIMEOUT = 10.0
# PostgreSQL NUMERIC(20, 10) stores at most 10 digits on each side of the point.
RATE_STEP = Decimal("0.0000000001")
RATE_LIMIT = Decimal("10000000000")


def _validated_rate(code: str, value: object) -> Decimal:
    try:
        rate = Decimal(str(value))
    except InvalidOperation as exc:
        raise ValueError(f"Invalid rate for {code}") from exc
    if not rate.is_finite() or not 0 < rate < RATE_LIMIT:
        raise ValueError(f"Invalid rate for {code}")

    # A positive value may still become zero or overflow when stored.
    stored = rate.quantize(RATE_STEP, rounding=ROUND_HALF_UP)
    if not 0 < stored < RATE_LIMIT:
        raise ValueError(f"Rate outside storage range for {code}")
    return rate


def fetch_rates_from_api(base_code: str = "USD") -> dict[str, Decimal]:
    return fetch_snapshot(base_code)[0]


def fetch_snapshot(base_code):
    base_code = base_code.upper()
    response = httpx.get(f"{BASE_URL}/{base_code}", timeout=TIMEOUT)
    response.raise_for_status()

    data = response.json(parse_float=Decimal)
    if not isinstance(data, dict):
        raise ValueError("Expected a JSON object")
    if data.get("result") != "success":
        raise ValueError(f"API error: {data.get('error-type', 'unknown')}")
    if data.get("base_code") != base_code:
        raise ValueError(f"Expected base currency {base_code}")

    quotes = data.get("rates")
    if not isinstance(quotes, dict) or not quotes:
        raise ValueError("Missing exchange rates")

    rates = {}
    for raw_code, value in quotes.items():
        if not (raw_code.isascii() and raw_code.isalpha() and len(raw_code) == 3):
            raise ValueError(f"Invalid currency code: {raw_code}")
        code = raw_code.upper()
        if code in rates:
            raise ValueError(f"Duplicate currency: {code}")
        rates[code] = _validated_rate(code, value)
        if code == base_code and rates[code] != 1:
            raise ValueError(f"Expected rate 1 for {code}")

    if rates.keys() == {base_code}:
        raise ValueError("No target currencies in response")
    return rates, int(data.get("time_next_update_unix") or 0)
