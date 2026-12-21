from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.currency import Currency
from app.schemas.compare import CompareRequest, CompareResponse
from app.services.compare import compare_offers

router = APIRouter()


@router.post(
    "/offers/compare", response_model=CompareResponse, summary="Сравнить выплаты с учётом комиссий"
)
def compare(payload: CompareRequest, db: Session = Depends(get_db)):
    """Сравнивает введённые предложения. Курсы банков не загружаются, деньги не переводятся."""
    codes = {payload.from_currency, payload.to_currency}
    known = set(db.scalars(select(Currency.code).where(Currency.code.in_(codes))))
    if missing := codes - known:
        raise HTTPException(
            status_code=404, detail=f"Unknown currencies: {', '.join(sorted(missing))}"
        )

    try:
        offers = compare_offers(payload.amount, payload.offers)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return CompareResponse(
        from_currency=payload.from_currency,
        to_currency=payload.to_currency,
        amount=payload.amount,
        offers=offers,
    )
