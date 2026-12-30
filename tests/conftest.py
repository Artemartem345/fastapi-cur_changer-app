import os
import shutil
import subprocess
from decimal import Decimal
from pathlib import Path
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url
from sqlalchemy.orm import sessionmaker

from app.core.config import settings
from app.db.base import Base
from app.db.session import get_db
from app.main import app
from app.models.conversion_history import ConversionHistory  # noqa: F401
from app.models.currency import Currency
from app.models.exchange_rate import ExchangeRate


@pytest.fixture(autouse=True)
def jwt_for_tests(monkeypatch):
    monkeypatch.setattr(settings, "JWT_SECRET", uuid4().hex + uuid4().hex)


@pytest.fixture(scope="session")
def test_engine():
    url = make_url(os.getenv("TEST_DATABASE_URL") or settings.DATABASE_URL)
    managed = not os.getenv("TEST_DATABASE_URL") and url.database != "currency_test"
    cmd = ["docker", "compose", "-p", "kross-pytest-" + uuid4().hex[:12], "-f", "compose.test.yaml"]
    root = Path(__file__).resolve().parents[1]

    try:
        if managed:
            try:
                subprocess.run(
                    [*cmd, "-f", "-", "up", "-d", "--wait", "test-db"],
                    cwd=root,
                    input='services: {test-db: {ports: ["127.0.0.1::5432"]}}',
                    text=True,
                    check=True,
                )

                addr = subprocess.check_output(
                    [*cmd, "port", "test-db", "5432"],
                    cwd=root,
                    text=True,
                ).strip()

            except (OSError, subprocess.CalledProcessError):
                pytest.exit("Запусти Docker или задай TEST_DATABASE_URL для currency_test", 2)

            if not addr.startswith("127.0.0.1:"):
                pytest.exit("Unexpected test database address", 2)

            url = make_url(f"postgresql+psycopg://currency:currency@{addr}/currency_test")

        if url.database != "currency_test":
            pytest.exit("Only currency_test is allowed", 2)

        engine = create_engine(url)

        try:
            yield engine
        finally:
            engine.dispose()

    finally:
        if managed and shutil.which("docker"):
            subprocess.run([*cmd, "down"], cwd=root, check=False)


def prepare_schema(conn):
    actual = conn.scalar(text("SELECT pg_catalog.current_database()"))
    if actual != "currency_test":
        raise RuntimeError(f"Unsafe test database: {actual}")

    schema = "qa_" + uuid4().hex
    conn.execute(text(f"CREATE SCHEMA {schema}"))
    conn.execute(text(f"SET LOCAL search_path TO {schema}"))

    if conn.scalar(text("SELECT pg_catalog.current_schema()")) != schema:
        raise RuntimeError("Unsafe test schema")

    Base.metadata.create_all(bind=conn)


@pytest.fixture
def sessions(test_engine):
    with test_engine.connect() as conn:
        tx = conn.begin()
        try:
            prepare_schema(conn)
            yield sessionmaker(bind=conn, autoflush=False, join_transaction_mode="create_savepoint")
        finally:
            tx.rollback()


@pytest.fixture
def client(sessions, monkeypatch):
    def override_get_db():
        with sessions() as db:
            yield db

    monkeypatch.setitem(app.dependency_overrides, get_db, override_get_db)
    with TestClient(app) as c:
        yield c


@pytest.fixture
def db_session(sessions):
    with sessions() as db:
        yield db


@pytest.fixture
def usd_quotes(db_session):
    usd, rub, eur = [Currency(code=code, name=code) for code in ("USD", "RUB", "EUR")]
    db_session.add_all([usd, rub, eur])
    db_session.flush()
    for target, rate in [(rub, "90"), (eur, "1.10")]:
        db_session.add(
            ExchangeRate(base_currency_id=usd.id, target_currency_id=target.id, rate=Decimal(rate))
        )
    db_session.commit()


@pytest.fixture
def signed_in(client):
    """A real registration and login in the current test transaction."""
    data = {"email": f"{uuid4()}@example.org", "password": uuid4().hex}
    registration = client.post("/auth/register", json=data)
    assert registration.status_code == 201
    login = client.post("/auth/login", json=data)
    assert login.status_code == 200
    tokens = login.json()
    headers = {"Authorization": f"Bearer {tokens['access_token']}"}
    return registration.json()["id"], headers, {"refresh_token": tokens["refresh_token"]}
