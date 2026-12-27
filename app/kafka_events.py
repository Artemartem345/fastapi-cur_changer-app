import json
import logging
import os
import re
import signal
from decimal import Decimal
from functools import lru_cache
from threading import Event

BROKER = os.getenv("KROSS_KAFKA")
TOPIC = "kross-conversions-v1"


@lru_cache
def producer():
    from confluent_kafka import Producer

    return Producer({
        "bootstrap.servers": BROKER,
        "enable.idempotence": True,
        "delivery.timeout.ms": 6000,
    })


def send(topic, key, data):
    p = producer()
    delivered = []

    p.produce(
        topic,
        key=key,
        value=json.dumps(data),
        on_delivery=lambda err, msg: delivered.append(err is None),
    )

    p.flush(8)

    if delivered != [True]:
        raise RuntimeError(f"Missing Kafka acknowledgement for {topic}")


def publish(saved, response):
    if not BROKER:
        return

    try:
        send(TOPIC, str(saved.id), {
            "event": "conversion.saved",
            "id": saved.id,
            "from": saved.from_currency,
            "to": saved.to_currency,
            "amount": f"{saved.amount:.2f}",
            "result": f"{saved.converted_amount:.2f}",
        })

        response.headers["X-Kafka"] = "published"

    except Exception:
        logging.exception("Kafka unconfirmed for conversion %s", saved.id)
        response.headers["X-Kafka"] = "unconfirmed"


def unique_fields(pairs):
    if len(dict(pairs)) != len(pairs):
        raise ValueError("Duplicate JSON field")

    return dict(pairs)


def validate(key, raw):
    try:
        d = json.loads(
            (raw or b"").decode(),
            object_pairs_hook=unique_fields,
        )
    except (ValueError, RecursionError) as exc:
        raise ValueError("Invalid JSON or duplicate field") from exc

    if not isinstance(d, dict) or d.get("event") != "conversion.saved":
        raise ValueError("Expected conversion.saved")

    i = d.get("id")

    if type(i) is not int or not 0 < i < 2**63:
        raise ValueError("id: expected positive int64")

    if key != str(i).encode():
        raise ValueError("Key does not match id")

    for field, pattern in [
        ("from", "[A-Z]{3}"),
        ("to", "[A-Z]{3}"),
        ("amount", r"[0-9]{1,14}(\.[0-9]{1,2})?"),
        ("result", r"[0-9]{1,34}(\.[0-9]{1,2})?"),
    ]:
        if not isinstance(d.get(field), str) or not re.fullmatch(pattern, d[field]):
            raise ValueError(f"{field}: invalid format")

    if Decimal(d["amount"]) <= 0:
        raise ValueError("amount must be positive")

    if set(d) != {"event", "id", "from", "to", "amount", "result"}:
        raise ValueError("Unexpected fields")

    return d


def route(db, key, raw, meta):
    from psycopg.types.json import Jsonb

    try:
        data = validate(key, raw)
    except ValueError as exc:
        return "kross-dlq", dict(meta, reason=str(exc))

    body = dict(data)
    for name in ("amount", "result"):
        body[name] = f"{Decimal(data[name]):.2f}"

    pos = (meta["partition"], meta["offset"])

    with db.transaction():
        db.execute(
            "INSERT INTO kross_qa.inbox (id,body,part,pos) "
            "VALUES (%s,%s,%s,%s) ON CONFLICT (id) DO NOTHING",
            (data["id"], Jsonb(body), *pos)
        )
        old, part, offset = db.execute(
            "SELECT body,part,pos FROM kross_qa.inbox WHERE id=%s",
            (data["id"],)
        ).fetchone()

    if body != old:
        return "kross-dlq", dict(meta, reason="ID conflict")

    if pos != (part, offset):
        return None, None

    return "kross-accepted", dict(meta, data=data)


def consume():
    import psycopg
    from confluent_kafka import Consumer, KafkaException, Producer, TopicPartition

    db = psycopg.connect(os.environ["KROSS_DB"], autocommit=True)

    db.execute("CREATE SCHEMA IF NOT EXISTS kross_qa")
    db.execute(
        "CREATE TABLE IF NOT EXISTS kross_qa.inbox ("
        "id bigint PRIMARY KEY, body jsonb NOT NULL, "
        "part int NOT NULL, pos bigint NOT NULL)"
    )

    p = Producer({
        "bootstrap.servers": BROKER,
        "transactional.id": "kross-validator-v1-0"
    })

    p.init_transactions(45)
    print("READY", flush=True)
    stop = Event()
    signal.signal(signal.SIGTERM, lambda *_: stop.set())

    c = Consumer({
        "bootstrap.servers": BROKER,
        "group.id": "kross-validator-v1",
        "session.timeout.ms": 12000,
        "auto.offset.reset": "earliest",
        "enable.auto.commit": False,
    })

    c.subscribe([TOPIC])

    try:
        while not stop.is_set():
            msg = c.poll(1)

            if msg is None:
                continue

            if msg.error():
                raise KafkaException(msg.error())

            meta = dict(
                topic=TOPIC,
                partition=msg.partition(),
                offset=msg.offset(),
            )

            key = (msg.key() or b"")[:128]
            target, payload = route(db, key, msg.value(), meta)

            p.begin_transaction()

            if target:
                p.produce(target, key=key, value=json.dumps(payload))

            nxt = TopicPartition(TOPIC, msg.partition(), msg.offset() + 1)
            p.send_offsets_to_transaction([nxt], c.consumer_group_metadata(), 15)
            p.commit_transaction(30)

            print(msg.offset(), repr(key), target or "DUPLICATE", flush=True)
    finally:
        c.close()
        db.close()


if __name__ == "__main__":
    consume()
