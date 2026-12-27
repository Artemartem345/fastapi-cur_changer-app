from datetime import datetime
from decimal import Decimal
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Header, HTTPException, Path, Query, Response
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import func, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.exc import NoResultFound
from sqlalchemy.orm import Session, aliased

from app.api.v1.auth import get_current_user
from app.db.session import get_db
from app.kafka_events import publish
from app.models.conversion_history import ConversionHistory as H
from app.models.currency import Currency
from app.models.user_create import User
from app.schemas.compare import CurrencyCode
from app.schemas.convert import ConvertResponse
from app.services.convert import convert

router = APIRouter(prefix="/conversions", tags=["History"])

DB = Annotated[Session, Depends(get_db)]
Owner = Annotated[User, Depends(get_current_user)]
ItemId = Annotated[int, Path(gt=0, le=2**63 - 1)]


class Calculation(BaseModel):
    model_config = ConfigDict(extra="forbid")

    from_currency: CurrencyCode
    to_currency: CurrencyCode
    amount: Decimal = Field(gt=0, max_digits=16, decimal_places=2)


class Saved(ConvertResponse):
    id: int
    created_at: datetime


def history(uid):
    src, dst = aliased(Currency), aliased(Currency)

    return (
        select(
            H.id,
            H.created_at,
            H.amount,
            H.rate,
            H.converted_amount,
            src.code.label("from_currency"),
            dst.code.label("to_currency"),
        )
        .join_from(H, src, src.id == H.from_currency_id)
        .join_from(H, dst, dst.id == H.to_currency_id)
        .where(H.user_id == uid, H.deleted_at.is_(None))
    )


@router.get("")
def recent(
    db: DB,
    user: Owner,
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0, le=2**63 - 1),
) -> list[Saved]:

    stmt = history(user.id).order_by(
        H.created_at.desc(),
        H.id.desc(),
    )

    return db.execute(stmt.limit(limit).offset(offset)).mappings().all()


@router.get("/{item_id}")
def read_one(item_id: ItemId, db: DB, user: Owner) -> Saved:

    row = db.execute(history(user.id).where(H.id == item_id)).mappings().one_or_none()

    if row is None:
        raise HTTPException(404, "Conversion not found")

    return Saved.model_validate(row)


@router.post("", status_code=201, responses={200: {"model": Saved}})
def save(
    body: Calculation,
    db: DB,
    user: Owner,
    response: Response,
    key: UUID = Header(alias="Idempotency-Key"),
) -> Saved:

    uid = user.id

    lookup = select(H).where(
        H.user_id == uid,
        H.idempotency_key == key,
    )

    previous = db.scalar(lookup)

    if previous is None:
        src, dst = body.from_currency, body.to_currency

        try:
            result = convert(db, src, dst, body.amount)
        except (NoResultFound, ValueError) as exc:
            raise HTTPException(404, "Currency or rate not found") from exc

        codes = select(Currency.code, Currency.id).where(Currency.code.in_([src, dst]))

        ids = dict(db.execute(codes).all())

        stmt = (
            insert(H)
            .values(
                user_id=uid,
                idempotency_key=key,
                amount=body.amount,
                from_currency_id=ids[src],
                to_currency_id=ids[dst],
                rate=result["rate"],
                converted_amount=result["converted_amount"],
            )
            .on_conflict_do_nothing(constraint="uq_history_user_key")
            .returning(H.id)
        )

        new_id = db.scalar(stmt)

        if new_id is not None:
            saved = read_one(new_id, db, user)
            db.commit()
            publish(saved, response)
            return saved

        previous = db.scalars(lookup).one()

    if previous.deleted_at is not None:
        raise HTTPException(410, "Conversion deleted")

    saved = read_one(previous.id, db, user)

    if (
        saved.from_currency,
        saved.to_currency,
        saved.amount,
    ) != (
        body.from_currency,
        body.to_currency,
        body.amount,
    ):
        raise HTTPException(
            409,
            "Idempotency-Key already used for another calculation",
        )

    response.status_code = 200

    return saved


@router.delete("/{item_id}", status_code=204)
def hide(item_id: ItemId, db: DB, user: Owner):

    stmt = (
        update(H)
        .where(
            H.id == item_id,
            H.user_id == user.id,
            H.deleted_at.is_(None),
        )
        .values(deleted_at=func.now())
        .returning(H.id)
    )

    if db.scalar(stmt) is None:
        raise HTTPException(404, "Conversion not found")

    db.commit()

    return Response(status_code=204)
