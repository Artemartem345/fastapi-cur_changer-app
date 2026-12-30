from decimal import Decimal
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import delete
from sqlalchemy.exc import IntegrityError, NoResultFound
from sqlalchemy.orm import Session

from app.api.v1.auth import get_current_user
from app.db.session import get_db
from app.models.rate_alert import Alert
from app.models.user_create import User
from app.schemas.compare import CurrencyCode
from app.services.convert import get_cross_rate

router = APIRouter(prefix="/alerts", tags=["Rate alerts"])

DB = Annotated[Session, Depends(get_db)]
Owner = Annotated[User, Depends(get_current_user)]


class Rule(BaseModel):
    model_config = ConfigDict(extra="forbid")

    src: CurrencyCode
    dst: CurrencyCode
    side: Literal["gte", "lte"]
    level: Decimal = Field(gt=0, max_digits=20, decimal_places=10)


def render(a, user):
    level = format(a.level.normalize(), "f")

    preview = None

    if a.hit is not None:
        sign = "не ниже" if a.side == "gte" else "не выше"

        preview = {
            "to": user.email if "@" in user.email else "user@example.test",
            "subject": f"Кросс · {a.src} → {a.dst}",
            "body": f"Курс достиг цели. 1 {a.src} = {a.hit} {a.dst}. Условие — {sign} {level}.",
        }

    return dict(
        id=a.id,
        src=a.src,
        dst=a.dst,
        level=level,
        side=a.side,
        preview=preview,
    )


@router.get("")
def alerts(db: DB, user: Owner, response: Response):
    response.headers["Cache-Control"] = "private, no-store"

    rows = db.query(Alert).filter_by(user_id=user.id).order_by(Alert.id.desc())

    return [render(a, user) for a in rows]


@router.post("", status_code=201)
def create(rule: Rule, db: DB, user: Owner):
    if rule.src == rule.dst:
        raise HTTPException(422, "Currencies must differ")

    a = Alert(user_id=user.id, **rule.model_dump())

    try:
        a.check(get_cross_rate(db, a.src, a.dst))
    except (NoResultFound, ValueError):
        raise HTTPException(404, "Rate unavailable") from None

    db.add(a)

    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()

        if exc.orig.sqlstate != "23505":
            raise

        raise HTTPException(409, "Already watching this threshold") from None

    return render(a, user)


@router.delete("/{alert_id}", status_code=204)
def remove(alert_id: int, db: DB, user: Owner):
    result = db.execute(delete(Alert).filter_by(id=alert_id, user_id=user.id))

    if not result.rowcount:
        raise HTTPException(404, "Alert not found")

    db.commit()

    return Response(status_code=204)
