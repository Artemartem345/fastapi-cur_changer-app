from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.schemas.convert import ConvertRequest, ConvertResponse
from app.services.convert import convert

router = APIRouter()


@router.post("/convert", response_model=ConvertResponse)
def convert_endpoint(payload: ConvertRequest, db: Session = Depends(get_db)):
    return convert(db, payload.from_currency, payload.to_currency, payload.amount)