from unittest.mock import MagicMock

import pytest

from app.api.v1 import mail


@pytest.mark.critical
def test_gmail(client, signed_in, monkeypatch):
    monkeypatch.delenv("KROSS_MAIL_MODE", raising=False)
    path = "/alerts/test-email"
    h = signed_in[1]
    body = {"email": "Jane.Doe+qa@GMAIL.COM", "mode": "gmail"}
    conn = MagicMock()
    monkeypatch.setattr(mail.smtplib, "SMTP_SSL", conn)
    monkeypatch.setattr(mail, "next_send", 0)
    monkeypatch.delenv("KROSS_GMAIL_APP_PASSWORD", raising=False)

    assert client.post(path, json=body).status_code == 401
    assert client.post(path, headers=h, json=body).status_code == 503

    monkeypatch.setenv("KROSS_GMAIL_USER", "app@gmail.com")
    monkeypatch.setenv("KROSS_GMAIL_APP_PASSWORD", "test-only")

    for bad in ("", "a@mail.ru", "a@gmail.com.ru", "a..b@gmail.com", "a\r\nBcc:b@gmail.com"):
        assert client.post(path, headers=h, json={"email": bad}).status_code == 422

    conn.assert_not_called()

    r = client.post(path, headers=h, json=body)
    assert r.status_code == 200 and r.json() == {"status": "accepted"}
    assert client.post(path, headers=h, json=body).status_code == 429

    smtp = conn.return_value.__enter__.return_value
    smtp.send_message.assert_called_once()
    msg = smtp.send_message.call_args.args[0]

    assert msg["To"] == "jane.doe+qa@gmail.com"
    assert "тестовое оповещение" in msg["Subject"]

    monkeypatch.setattr(mail, "next_send", 0)
    smtp.login.side_effect = mail.smtplib.SMTPAuthenticationError(535, b"test-only")

    r = client.post(path, headers=h, json=body)
    assert r.status_code == 502 and "test-only" not in r.text
    smtp.send_message.assert_called_once()


@pytest.mark.critical
def test_local_mail(client, signed_in, monkeypatch):
    monkeypatch.setenv("KROSS_MAIL_MODE", "mailpit")
    monkeypatch.setattr(mail, "next_send", 0)
    smtp, remote = MagicMock(), MagicMock()
    monkeypatch.setattr(mail.smtplib, "SMTP", smtp)
    monkeypatch.setattr(mail.smtplib, "SMTP_SSL", remote)
    data = {"email": "demo@gmail.com"}
    r = client.post("/alerts/test-email", headers=signed_in[1], json=data)
    assert r.status_code == 200 and r.json() == {"status": "captured"}
    smtp.assert_called_once_with("mailpit", 1025, timeout=5)
    sent = smtp.return_value.__enter__.return_value.send_message
    assert sent.call_args.args[0]["To"] == data["email"]
    monkeypatch.setattr(mail, "next_send", 0)
    smtp.side_effect = ConnectionRefusedError()
    assert client.post("/alerts/test-email", headers=signed_in[1], json=data).status_code == 502
    remote.assert_not_called()
