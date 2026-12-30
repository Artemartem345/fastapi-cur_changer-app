import os
import re
import smtplib
import ssl
from email.message import EmailMessage
from pathlib import Path
from threading import Lock
from time import monotonic

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.api.v1.auth import get_current_user

router = APIRouter(tags=["Notifications"])
gmail = re.compile(r"[a-z0-9]+(?:\.[a-z0-9]+)*(?:\+[a-z0-9_-]+(?:\.[a-z0-9_-]+)*)?@gmail\.com")
lock = Lock()
next_send = 0.0


secret = Path("/dev/shm/kross-gmail")


def config():
    try:
        return "gmail", *secret.read_text().splitlines()
    except FileNotFoundError:
        if os.getenv("KROSS_MAIL_MODE") == "mailpit":
            return "mailpit", "", ""
        return "gmail", os.getenv("KROSS_GMAIL_USER", ""), os.getenv("KROSS_GMAIL_APP_PASSWORD", "")


@router.get("/alerts/mail-mode")
def mail_mode():
    return {"mode": config()[0]}


class Recipient(BaseModel):
    model_config = ConfigDict(extra="forbid")
    mode: str = "mailpit"
    email: str = Field(max_length=254)

    @field_validator("email")
    @classmethod
    def validate_gmail(cls, value):
        addr = value.strip(" ").lower()
        if not value.isascii() or not gmail.fullmatch(addr) or addr.index("@") > 64:
            raise ValueError("Use a Gmail address")
        return addr


@router.post("/alerts/test-email", dependencies=[Depends(get_current_user)])
def send_test_email(data: Recipient):
    global next_send
    mode, sender, password = config()

    if data.mode != mode:
        raise HTTPException(409, "Режим почты изменился. Откройте вкладку заново.")

    local = mode == "mailpit"
    if not local and (not gmail.fullmatch(sender) or not password or not password.isascii()):
        raise HTTPException(503, "Отправка почты пока не настроена. Письмо не отправлено.")

    with lock:
        if monotonic() < next_send:
            raise HTTPException(429, "Подождите 30 секунд перед повторной отправкой.")
        next_send = monotonic() + 30

    if local:
        sender = "notifications@kross.test"
    msg = EmailMessage()
    msg["From"], msg["To"] = sender, data.email
    msg["Subject"] = "Кросс — тестовое оповещение"
    msg.set_content("Это тестовое письмо от «Кросса». Если вы его видите, доставка работает.")

    try:
        if local:
            with smtplib.SMTP("mailpit", 1025, timeout=5) as smtp:
                smtp.send_message(msg)
            return {"status": "captured"}
        with smtplib.SMTP_SSL(
            "smtp.gmail.com", 465, context=ssl.create_default_context(), timeout=7
        ) as smtp:
            smtp.login(sender, password)
            smtp.send_message(msg)
    except smtplib.SMTPAuthenticationError:
        raise HTTPException(502, "Почтовый сервис отклонил вход отправителя.") from None
    except smtplib.SMTPRecipientsRefused:
        raise HTTPException(502, "Сервер отклонил адрес получателя.") from None
    except TimeoutError:
        raise HTTPException(504, "Нет ответа SMTP. Проверьте почту перед повтором.") from None
    except OSError:
        if local:
            raise HTTPException(502, "Не удалось передать письмо в Mailpit.") from None
        raise HTTPException(502, "Не удалось подтвердить отправку через Gmail.") from None

    return {"status": "accepted"}


if __name__ == "__main__":
    import sys
    from getpass import getpass
    from tempfile import NamedTemporaryFile

    if sys.argv[1] == "gmail":
        sender = input("Gmail отправителя: ").strip().lower()
        password = getpass("Пароль приложения Google: ").replace(" ", "")

        if not gmail.fullmatch(sender) or not re.fullmatch("[a-zA-Z0-9]{16}", password):
            sys.exit("Проверьте адрес и пароль приложения. Режим не изменился.")

        with NamedTemporaryFile("w", dir=secret.parent, delete=False) as tmp:
            print(sender, password, sep=chr(10), file=tmp)

        Path(tmp.name).replace(secret)
    else:
        secret.unlink(missing_ok=True)

    print("Режим", config()[0], "— откройте вкладку «Уведомления» заново")
