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
from app.models.currency import Currency  # noqa: F401
from app.models.exchange_rate import ExchangeRate  # noqa: F401

url = make_url(settings.DATABASE_URL).set(database="currency_test")
test_engine = create_engine(url)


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
def sessions():
    with test_engine.connect() as conn:
        tx = conn.begin()
        try:
            prepare_schema(conn)
            yield sessionmaker(
                bind=conn, autoflush=False, join_transaction_mode="create_savepoint"
            )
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
