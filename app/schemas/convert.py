from decimal import Decimal

from pydantic import BaseModel, Field


class ConvertRequest(BaseModel):
    from_currency: str = Field(..., min_length=3, max_length=3, examples=["USD"])
    to_currency: str = Field(..., min_length=3, max_length=3, examples=["RUB"])
    amount: Decimal = Field(..., gt=0, examples=["100.00"])


class ConvertResponse(BaseModel):
    from_currency: str
    to_currency: str
    amount: Decimal
    rate: Decimal
    converted_amount: Decimal
