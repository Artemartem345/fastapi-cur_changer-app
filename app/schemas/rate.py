from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel


class RateOut(BaseModel):
    base_code: str
    target_code: str
    rate: Decimal
    fetched_at: datetime
