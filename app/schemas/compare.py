from decimal import Decimal
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

CurrencyCode = Annotated[str, StringConstraints(pattern=r"^[a-zA-Z]{3}$", to_upper=True)]


class Offer(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    name: str = Field(min_length=1, max_length=80)
    rate: Decimal = Field(
        gt=0,
        max_digits=20,
        decimal_places=10,
        description="Сколько получаем за единицу исходной валюты до комиссий",
    )
    fee_percent: Decimal = Field(
        default=Decimal("0"),
        ge=0,
        lt=100,
        max_digits=6,
        decimal_places=4,
        description="Процент от суммы после обмена до вычета комиссий",
    )
    fixed_fee: Decimal = Field(
        default=Decimal("0"),
        ge=0,
        max_digits=16,
        decimal_places=2,
        description="Фиксированная комиссия в получаемой валюте",
    )


class CompareRequest(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        json_schema_extra={
            "examples": [
                {
                    "from_currency": "USD",
                    "to_currency": "RUB",
                    "amount": "100.00",
                    "offers": [
                        {"name": "A", "rate": "92", "fixed_fee": "300"},
                        {"name": "B", "rate": "90"},
                    ],
                }
            ]
        },
    )

    from_currency: CurrencyCode
    to_currency: CurrencyCode
    amount: Decimal = Field(gt=0, max_digits=16, decimal_places=2)
    offers: list[Offer] = Field(min_length=2, max_length=20)

    @model_validator(mode="after")
    def check_offers(self):
        if self.from_currency == self.to_currency:
            raise ValueError("Currencies must differ")
        if len({offer.name.casefold() for offer in self.offers}) != len(self.offers):
            raise ValueError("Offer names must be unique")
        return self


class RankedOffer(BaseModel):
    name: str
    received: Decimal
    gap: Decimal = Field(description="Разница с максимальной выплатой в получаемой валюте")


class CompareResponse(BaseModel):
    from_currency: str
    to_currency: str
    amount: Decimal
    offers: list[RankedOffer]
