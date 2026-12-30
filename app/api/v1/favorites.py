from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import BaseModel
from sqlalchemy import delete, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.api.v1.auth import get_current_user
from app.db.session import get_db
from app.models.currency import Currency
from app.models.favorite import FavoriteCurrency, FavoritePair
from app.models.user_create import User
from app.schemas.compare import CurrencyCode

router = APIRouter(prefix="/favorites", tags=["Favorites"])
DB = Annotated[Session, Depends(get_db)]
Owner = Annotated[User, Depends(get_current_user)]


class Pair(BaseModel):
    from_currency: CurrencyCode
    to_currency: CurrencyCode


class Favorites(BaseModel):
    currencies: list[CurrencyCode]
    pairs: list[Pair]


def require_currencies(db: Session, *codes: str) -> None:
    # Keep referenced codes valid until the insert commits.
    stmt = (
        select(Currency.code)
        .where(Currency.code.in_(codes))
        .with_for_update(read=True, key_share=True)
    )
    if set(db.scalars(stmt)) != set(codes):
        raise HTTPException(404, "Currency not found")


@router.get("")
def list_favorites(db: DB, user: Owner, response: Response) -> Favorites:
    response.headers["Cache-Control"] = "private, no-store"
    currencies = (
        select(FavoriteCurrency.code)
        .where(FavoriteCurrency.user_id == user.id)
        .order_by(FavoriteCurrency.code)
    )
    pairs = (
        select(FavoritePair.from_currency, FavoritePair.to_currency)
        .where(FavoritePair.user_id == user.id)
        .order_by(FavoritePair.from_currency, FavoritePair.to_currency)
    )
    return Favorites(
        currencies=db.scalars(currencies).all(),
        pairs=db.execute(pairs).mappings().all(),
    )


@router.put("/currencies/{code}", status_code=204)
def add_currency(code: CurrencyCode, db: DB, user: Owner):
    require_currencies(db, code)
    db.execute(insert(FavoriteCurrency).values(user_id=user.id, code=code).on_conflict_do_nothing())
    db.commit()
    return Response(status_code=204)


@router.delete("/currencies/{code}", status_code=204)
def remove_currency(code: CurrencyCode, db: DB, user: Owner):
    db.execute(delete(FavoriteCurrency).filter_by(user_id=user.id, code=code))
    db.commit()
    return Response(status_code=204)


@router.put("/pairs/{from_currency}/{to_currency}", status_code=204)
def add_pair(from_currency: CurrencyCode, to_currency: CurrencyCode, db: DB, user: Owner):
    if from_currency == to_currency:
        raise HTTPException(422, "Currencies must differ")
    require_currencies(db, from_currency, to_currency)
    db.execute(
        insert(FavoritePair)
        .values(user_id=user.id, from_currency=from_currency, to_currency=to_currency)
        .on_conflict_do_nothing()
    )
    db.commit()
    return Response(status_code=204)


@router.delete("/pairs/{from_currency}/{to_currency}", status_code=204)
def remove_pair(from_currency: CurrencyCode, to_currency: CurrencyCode, db: DB, user: Owner):
    db.execute(
        delete(FavoritePair).filter_by(
            user_id=user.id, from_currency=from_currency, to_currency=to_currency
        )
    )
    db.commit()
    return Response(status_code=204)
