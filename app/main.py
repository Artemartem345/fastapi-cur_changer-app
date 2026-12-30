import logging
from time import perf_counter
from uuid import uuid4

from fastapi import FastAPI

from app.api.v1.alerts import router as alerts_router
from app.api.v1.auth import router as auth_router
from app.api.v1.compare import router as compare_router
from app.api.v1.conversions import router as conversions_router
from app.api.v1.convert import router as convert_router
from app.api.v1.currencies import router as currencies_router
from app.api.v1.favorites import router as favorites_router
from app.api.v1.health import router as health_router
from app.api.v1.mail import router as mail_router
from app.api.v1.rates import router as rates_router
from app.services.auto_rates import lifespan

app = FastAPI(title="Currency Exchange API", version="0.1.0", lifespan=lifespan)


@app.get("/rates/status")
def rate_status():
    return getattr(app.state, "rates", {"state": "idle"})



app.include_router(health_router)
app.include_router(currencies_router)
app.include_router(compare_router)
app.include_router(convert_router)
app.include_router(rates_router)
app.include_router(auth_router)
app.include_router(mail_router)
app.include_router(alerts_router)
app.include_router(conversions_router)
app.include_router(favorites_router)


@app.middleware("http")
async def log_request(request, call_next):
    started = perf_counter()
    rid = uuid4().hex
    status = 500

    try:
        response = await call_next(request)
        status = response.status_code
        response.headers["X-Request-ID"] = rid

        return response

    finally:
        route = getattr(
            request.scope.get("route"),
            "path",
            "unmatched",
        )

        logging.getLogger("uvicorn.error.currency").info(
            "request_id=%s method=%s route=%s status=%s duration_ms=%.1f",
            rid,
            request.method,
            route,
            status,
            (perf_counter() - started) * 1000,
        )


@app.get("/", include_in_schema=False)
def home():
    from pathlib import Path

    from fastapi.responses import FileResponse

    return FileResponse(Path(__file__).with_name("index.html"))
