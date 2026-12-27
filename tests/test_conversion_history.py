from datetime import datetime, timezone
from decimal import Decimal
from uuid import uuid4

import pytest
from sqlalchemy.exc import IntegrityError

from app.models.conversion_history import ConversionHistory
from app.models.currency import Currency
from app.models.user_create import User


@pytest.fixture
def history_data(db_session):
    usd, rub = [Currency(code=code, name=code) for code in ("USD", "RUB")]
    owners = [User(email=f"{uuid4()}@example.org", hashed_password="disabled") for _ in range(2)]
    db_session.add_all([usd, rub, *owners])
    db_session.flush()
    fields = dict(
        user_id=owners[0].id,
        from_currency_id=usd.id,
        to_currency_id=rub.id,
        amount=Decimal("100"),
        rate=Decimal("90"),
        converted_amount=Decimal("9000.00"),
        idempotency_key=uuid4(),
    )
    return fields, owners[1].id


@pytest.mark.critical
@pytest.mark.parametrize("hidden", [False, True])
def test_cannot_reuse_key_for_same_user(db_session, history_data, hidden):
    fields, _ = history_data
    first = ConversionHistory(**fields)
    if hidden:
        first.deleted_at = datetime.now(timezone.utc)
    db_session.add(first)
    db_session.flush()
    with pytest.raises(IntegrityError) as error, db_session.begin_nested():
        db_session.add(ConversionHistory(**fields))
        db_session.flush()
    assert error.value.orig.diag.constraint_name == "uq_history_user_key"
    assert db_session.query(ConversionHistory).count() == 1


@pytest.mark.critical
def test_key_is_scoped_to_user(db_session, history_data):
    fields, other_id = history_data
    db_session.add(ConversionHistory(**fields))
    db_session.add(ConversionHistory(**{**fields, "user_id": other_id}))
    db_session.flush()
    assert db_session.query(ConversionHistory).count() == 2


@pytest.mark.critical
def test_independent_requests_keep_original_precision(db_session, history_data):
    fields, _ = history_data
    fields.update(amount=Decimal("0.005"), converted_amount=Decimal("0.45"))
    db_session.add(ConversionHistory(**fields))
    db_session.add(ConversionHistory(**{**fields, "idempotency_key": uuid4()}))
    db_session.flush()
    db_session.expire_all()
    rows = db_session.query(ConversionHistory).all()
    assert len(rows) == 2
    for row in rows:
        assert row.created_at.tzinfo is not None
        assert row.amount == fields["amount"]
        assert row.converted_amount == fields["converted_amount"]
        assert row.rate == fields["rate"]
