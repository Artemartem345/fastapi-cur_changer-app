from decimal import Decimal

import pytest

from app.api.v1 import mail
from app.models.exchange_rate import ExchangeRate
from app.services import auto_rates as auto


@pytest.mark.critical
def test_periodic(sessions, db_session, monkeypatch):
    assert auto.INTERVAL == 300
    monkeypatch.setattr(auto, "SessionLocal", sessions)

    rates = {"USD": Decimal(1), "RUB": Decimal(95), "EUR": Decimal("0.9")}

    monkeypatch.setattr(auto, "fetch_snapshot", lambda code: (rates, 123))

    assert auto.refresh() == (123, "updated")
    assert auto.refresh() == (123, "unchanged")

    rates["RUB"] = Decimal(101)
    assert auto.refresh()[1] == "updated"

    del rates["RUB"]

    with pytest.raises(ValueError):
        auto.refresh()

    assert db_session.query(ExchangeRate).count() == 4


@pytest.mark.critical
def test_mail_switch(client, signed_in, tmp_path, monkeypatch):
    monkeypatch.setenv("KROSS_MAIL_MODE", "mailpit")
    monkeypatch.setattr(mail, "secret", tmp_path / "local")

    assert client.get("/alerts/mail-mode").json() == {"mode": "mailpit"}

    mail.secret.write_text("sender@gmail.com" + chr(10) + "test")

    assert client.get("/alerts/mail-mode").json() == {"mode": "gmail"}

    body = {"email": "test@gmail.com", "mode": "mailpit"}

    assert client.post("/alerts/test-email", headers=signed_in[1], json=body).status_code == 409
