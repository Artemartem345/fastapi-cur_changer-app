from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.schemas.rate import RateOut
from app.services.rates_query import get_latest_rates, get_rate_history

router = APIRouter()


@router.get("/rates", response_model=list[RateOut])
def list_rates(
    base: str = Query("USD", min_length=3, max_length=3),
    target: str | None = Query(None, min_length=3, max_length=3),
    db: Session = Depends(get_db),
):
    try:
        return get_latest_rates(db, base, target)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.get("/rates/history", response_model=list[RateOut])
def rates_history(
    base: str = Query(..., min_length=3, max_length=3),
    target: str = Query(..., min_length=3, max_length=3),
    limit: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    try:
        return get_rate_history(db, base, target, limit)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
