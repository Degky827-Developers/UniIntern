import json

import fakeredis
import pytest
from uniintern_common import events


@pytest.fixture
def fake_redis(monkeypatch: pytest.MonkeyPatch) -> fakeredis.FakeRedis:
    server = fakeredis.FakeServer()
    client = fakeredis.FakeRedis(server=server, decode_responses=True)
    monkeypatch.setattr(events, "_client", client)
    return client


def test_publish_writes_type_payload_and_ts(fake_redis: fakeredis.FakeRedis):
    msg_id = events.publish("user.registered", {"user_id": "u-1", "role": "student"})

    entries = fake_redis.xrange(events.STREAM_NAME, "-", "+")
    assert len(entries) == 1
    entry_id, fields = entries[0]
    assert entry_id == msg_id
    assert fields["type"] == "user.registered"
    assert json.loads(fields["payload"]) == {"user_id": "u-1", "role": "student"}
    assert float(fields["ts"]) > 0


def test_consume_two_groups_both_receive_and_ack(fake_redis: fakeredis.FakeRedis):
    events.publish("placement.approved", {"placement_id": "p-1"})

    gen_a = events.consume("academic-group", "c1", block_ms=10, count=1)
    msg_id_a, event_type_a, payload_a, _ = next(gen_a)
    assert event_type_a == "placement.approved"
    assert payload_a == {"placement_id": "p-1"}

    # Before advancing generator, message is still pending (not yet ACKed).
    pending_before = fake_redis.xpending(events.STREAM_NAME, "academic-group")
    assert pending_before["pending"] == 1

    # Advance generator (simulating consumer finishing loop body) to trigger XACK.
    events.publish("placement.approved", {"placement_id": "p-2"})
    msg_id_a2, _, payload_a2, _ = next(gen_a)
    assert payload_a2 == {"placement_id": "p-2"}
    assert msg_id_a2 != msg_id_a

    # First message is now ACKed; only second is pending until next iteration.
    pending_after = fake_redis.xpending(events.STREAM_NAME, "academic-group")
    assert pending_after["pending"] == 1

    # Second consumer group also receives both events independently.
    gen_b = events.consume("notification-group", "c2", block_ms=10, count=1)
    _, _, payload_b1, _ = next(gen_b)
    _, _, payload_b2, _ = next(gen_b)
    assert payload_b1 == {"placement_id": "p-1"}
    assert payload_b2 == {"placement_id": "p-2"}
