from fastapi import FastAPI

from app.api.v1.auth import router as auth_router
from app.api.v1.compare import router as compare_router
from app.api.v1.conversions import router as conversions_router
from app.api.v1.convert import router as convert_router
from app.api.v1.currencies import router as currencies_router
from app.api.v1.health import router as health_router
from app.api.v1.rates import router as rates_router

app = FastAPI(title="Currency Exchange API", version="0.1.0")

app.include_router(health_router)
app.include_router(currencies_router)
app.include_router(compare_router)
app.include_router(convert_router)
app.include_router(rates_router)
app.include_router(auth_router)
app.include_router(conversions_router)
