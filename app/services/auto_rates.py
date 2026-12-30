import asyncio
import logging
import os
from contextlib import asynccontextmanager, suppress
from decimal import ROUND_HALF_UP
from time import monotonic, time

import httpx
from sqlalchemy import text

from app.db.session import SessionLocal
from app.services.external_rates import RATE_STEP, fetch_snapshot
from app.services.rates_query import get_latest_rates
from app.services.rates_sync import save_rates

INTERVAL = 300
log = logging.getLogger("uvicorn.error")


def refresh():
    rates, due = fetch_snapshot("USD")
    incoming = {k: v.quantize(RATE_STEP, ROUND_HALF_UP) for k, v in rates.items() if k != "USD"}

    with SessionLocal() as db:
        db.execute(text("SELECT pg_advisory_xact_lock(72005001)"))

        try:
            old = {r["target_code"]: r["rate"] for r in get_latest_rates(db)}
        except ValueError:
            old = {}

        if old == incoming:
            return due, "unchanged"

        if not incoming or not old.keys() <= incoming.keys():
            raise ValueError("Incomplete USD snapshot")

        save_rates(db, "USD", rates)

    return due, "updated"


async def run(app, due):
    state = "cached"

    while True:
        start = monotonic()

        if state != "error":
            state = "cached"

        if time() >= due:
            try:
                due, state = await asyncio.to_thread(refresh)
            except Exception as exc:
                state = "error"
                if isinstance(exc, httpx.HTTPStatusError) and exc.response.status_code == 429:
                    due = time() + 1200
                log.warning("rates: %s, keeping previous data", type(exc).__name__)

        app.state.rates = dict(state=state, checked=int(time()), next_update=due)
        log.info("rates: %s, interval=%ss", state, INTERVAL)

        await asyncio.sleep(max(1, INTERVAL - (monotonic() - start)))


@asynccontextmanager
async def lifespan(app):
    flag = os.getenv("KROSS_AUTO_RATES")

    if flag not in {"now", "wait", "1"}:
        yield
        return

    task = asyncio.create_task(run(app, time() + INTERVAL if flag == "wait" else 0))

    try:
        yield
    finally:
        task.cancel()
        with suppress(asyncio.CancelledError):
            await task
