from decimal import Decimal

import httpx

BASE_URL = "https://open.er-api.com/v6/latest"
TIMEOUT = 10.0


def fetch_rates_from_api(base_code: str = "USD") -> dict[str, Decimal]:
    url = f"{BASE_URL}/{base_code.upper()}"
    response = httpx.get(url, timeout=TIMEOUT)
    response.raise_for_status()

    data = response.json()
    if data.get("result") != "success":
        raise ValueError(f"API error: {data.get('error-type', 'unknown')}")

    return {
        code.upper(): Decimal(str(value))
        for code, value in data["rates"].items()
    }