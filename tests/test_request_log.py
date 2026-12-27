import logging
from uuid import UUID

import pytest


@pytest.mark.major
def test_request_id(client, caplog):
    caplog.set_level(logging.INFO, logger="uvicorn.error.currency")

    a = client.get("/health")
    b = client.get("/health")

    rid = a.headers["X-Request-ID"]

    assert UUID(rid).version == 4
    assert rid != b.headers["X-Request-ID"]

    assert f"request_id={rid} method=GET route=/health status=200" in caplog.text


@pytest.mark.critical
def test_request_log_privacy(client, caplog):
    caplog.set_level(logging.INFO, logger="uvicorn.error.currency")

    response = client.post(
        "/convert?x=query_marker",
        headers={"Authorization": "Bearer header_marker"},
        json={"amount": "body_marker"},
    )

    assert response.status_code == 422

    lines = [r.message for r in caplog.records if r.name == "uvicorn.error.currency"]

    assert len(lines) == 1
    assert response.headers["X-Request-ID"] in lines[0]
    assert "route=/convert status=422 duration_ms=" in lines[0]
    assert "_marker" not in lines[0]
