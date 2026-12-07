import json
import os
import time
from collections.abc import Iterator
from typing import Any

import redis

STREAM_NAME = "events"

_client: redis.Redis | None = None


def _get_redis() -> redis.Redis:
    """Return a lazily initialized, cached Redis client."""
    global _client
    if _client is None:
        url = os.getenv("REDIS_URL", "redis://redis:6379/0")
        _client = redis.Redis.from_url(
            url,
            decode_responses=True,
            socket_connect_timeout=2,
            socket_timeout=5,
        )
    return _client


def publish(event_type: str, payload: dict[str, Any]) -> str:
    """Publish an event to the shared Redis stream."""
    client = _get_redis()
    msg_id: str = client.xadd(
        STREAM_NAME,
        {
            "type": event_type,
            "payload": json.dumps(payload),
            "ts": str(time.time()),
        },
    )
    return msg_id


def consume(
    group: str,
    consumer: str,
    *,
    block_ms: int = 5000,
    count: int = 10,
) -> Iterator[tuple[str, str, dict[str, Any], float]]:
    """Yield (message_id, event_type, payload, ts) from the Redis stream consumer group.

    Acknowledges each message only after the consumer finishes processing it.
    """
    client = _get_redis()
    try:
        client.xgroup_create(STREAM_NAME, group, id="0", mkstream=True)
    except redis.ResponseError as exc:
        if "BUSYGROUP" not in str(exc):
            raise

    while True:
        entries = client.xreadgroup(
            groupname=group,
            consumername=consumer,
            streams={STREAM_NAME: ">"},
            count=count,
            block=block_ms,
        )
        if not entries:
            continue
        for _, messages in entries:
            for msg_id, fields in messages:
                event_type = fields["type"]
                payload = json.loads(fields["payload"])
                ts = float(fields["ts"])
                yield msg_id, event_type, payload, ts
                client.xack(STREAM_NAME, group, msg_id)
