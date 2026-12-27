import json
from uuid import uuid4

import pytest

from app import kafka_events as k


@pytest.mark.critical
def test_publish_once(client, signed_in, usd_quotes, monkeypatch):
    _, headers, _ = signed_in

    headers["Idempotency-Key"] = str(uuid4())

    data = {
        "amount": "100",
        "from_currency": "USD",
        "to_currency": "RUB",
    }

    sent = []

    monkeypatch.setattr(k, "BROKER", "test")
    monkeypatch.setattr(k, "send", lambda *args: sent.append(args))

    for status in (201, 200):
        assert client.post(
            "/conversions", json=data, headers=headers
        ).status_code == status

    assert len(sent) == 1

    topic, key, event = sent[0]

    assert topic == "kross-conversions-v1"
    assert k.validate(key.encode(), json.dumps(event).encode())["result"] == "9000.00"


@pytest.mark.major
@pytest.mark.parametrize("raw", [b"{", b"{}", b'{"id":1,"id":2}', None])
def test_bad_json(raw):
    with pytest.raises(ValueError):
        k.validate(b"999", raw)
