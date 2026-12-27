"""Prepare an isolated, single-broker demo before starting the validator."""

import sys

from confluent_kafka import KafkaError, KafkaException
from confluent_kafka.admin import AdminClient, NewTopic

from app.kafka_events import BROKER, TOPIC, consume


def ensure_topics(admin):
    topics = [
        NewTopic(name, num_partitions=1, replication_factor=1)
        for name in (TOPIC, "kross-accepted", "kross-dlq")
    ]
    for future in admin.create_topics(topics, request_timeout=60).values():
        try:
            future.result()
        except KafkaException as exc:
            if exc.args[0].code() != KafkaError.TOPIC_ALREADY_EXISTS:
                raise


if __name__ == "__main__":
    admin = AdminClient({"bootstrap.servers": BROKER})
    if sys.argv[1:] == ["--health"]:
        group = "kross-validator-v1"
        info = admin.describe_consumer_groups([group], request_timeout=4)[group].result()
        assigned = [
            tp.topic for member in info.members for tp in member.assignment.topic_partitions
        ]
        sys.exit(0 if TOPIC in assigned else 1)

    ensure_topics(admin)
    consume()
