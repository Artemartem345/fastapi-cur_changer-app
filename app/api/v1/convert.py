from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.exc import NoResultFound
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.schemas.convert import ConvertRequest, ConvertResponse
from app.services.convert import convert

router = APIRouter()


@router.post("/convert", response_model=ConvertResponse)
def convert_endpoint(payload: ConvertRequest, db: Session = Depends(get_db)):
    try:
        return convert(db, payload.from_currency, payload.to_currency, payload.amount)
    except (NoResultFound, ValueError) as e:
        raise HTTPException(status_code=404, detail=str(e))
