"""Initialize the local Compose instance and hand PID 1 to Uvicorn."""

import os
import secrets
import subprocess
import sys
from datetime import datetime
from decimal import Decimal
from pathlib import Path

import httpx

from app.db.session import SessionLocal
from app.models.exchange_rate import ExchangeRate
from app.services.external_rates import fetch_rates_from_api
from app.services.rates_sync import save_rates


def prepare_key(path: Path) -> None:
    if os.getenv("JWT_SECRET", "").strip() not in ("", "change-me"):
        return
    if not path.exists():
        path.write_text(secrets.token_hex(32))
    key = path.read_text().strip()
    if len(key) != 64:
        raise RuntimeError("Invalid local JWT key file")
    os.environ["JWT_SECRET"] = key


def initialize_rates(db):
    if db.query(ExchangeRate.id).first() is not None:
        return
    try:
        rates = fetch_rates_from_api("USD")
    except (httpx.HTTPError, ValueError) as exc:
        # Historical USD quotes from https://open.er-api.com/v6/latest/USD
        print(f"Provider unavailable ({type(exc).__name__}). Using 2026-12-23 snapshot.")
        rates = {
            "RUB": Decimal("82.667452"),
            "KZT": Decimal("463.537126"),
            "EUR": Decimal("0.934368"),
            "CNY": Decimal("6.712404"),
            "GBP": Decimal("0.781844"),
            "JPY": Decimal("161.641948"),
        }
        return save_rates(db, "USD", rates, datetime(2026, 12, 23, 0, 2, 31))
    return save_rates(db, "USD", rates)


if __name__ == "__main__":
    os.umask(0o077)
    prepare_key(Path("/app/state/jwt"))
    subprocess.run([sys.executable, "-m", "alembic", "upgrade", "head"], check=True)
    with SessionLocal() as session:
        result = initialize_rates(session)
        if result:
            print(result)
    os.execlp("uvicorn", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000")
