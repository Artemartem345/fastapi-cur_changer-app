from decimal import ROUND_HALF_UP, Decimal, localcontext

from app.schemas.compare import Offer, RankedOffer


def compare_offers(amount: Decimal, offers: list[Offer]) -> list[RankedOffer]:
    payouts = []
    with localcontext() as ctx:
        # Inputs allow 16 digits for amount, 20 for rate and 6 for percentage.
        ctx.prec = 48
        for offer in offers:
            gross = amount * offer.rate
            net = gross - gross * offer.fee_percent / 100 - offer.fixed_fee
            received = net.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
            if received <= 0:
                raise ValueError(f"Non-positive payout for {offer.name}")
            payouts.append((offer.name, received))

        # Equal payouts keep the input order and share the same gap.
        payouts.sort(key=lambda item: item[1], reverse=True)
        best = payouts[0][1]
        return [RankedOffer(name=name, received=value, gap=best - value) for name, value in payouts]
