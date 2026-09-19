"""Synthetic integrity attacks; these do not claim authentication or durability."""
import pytest

from core import ObservationLedger, ObservationRecord
from core.ledger import ENTRY_SCHEMA_VERSION
from core.serialization import content_digest


def synthetic_ledger():
    ledger = ObservationLedger()
    for index in range(3):
        ledger.append(ObservationRecord(task=f"synthetic-{index}", expected=index,
                                       observed=index, confidence=.9, metrics={"nested": [index]}))
    return ledger


def test_append_and_all_exports_are_detached():
    record = ObservationRecord(expected=[1], observed=[1], confidence=.9, metrics={"nested": [1]})
    ledger = ObservationLedger()
    returned = ledger.append(record)
    original = ledger.get_all()
    record.metrics["nested"].append(2)
    record.expected.append(2)
    record.errors.append("synthetic-later-error")
    returned.observation["metrics"]["nested"].append(3)
    returned.entry_hash = "changed"
    exported = ledger.get_all()
    exported[0]["observation"]["observed"].append(4)
    exported.clear()
    assert ledger.get_all() == original
    assert ledger.verify() == (True, [])


@pytest.mark.parametrize("field,value", [
    ("sequence", 99), ("previous_entry_hash", "f" * 64),
    ("observation_hash", "e" * 64), ("entry_hash", "d" * 64),
    ("schema_version", "unsupported"), ("sequence", True),
])
def test_each_entry_commitment_field_is_verified(field, value):
    ledger = synthetic_ledger()
    setattr(ledger._entries[1], field, value)
    assert ledger.verify()[0] is False


def test_audit_local_history_rewrite_no_longer_passes():
    ledger = synthetic_ledger()
    old_head = ledger.get_all()[-1]["entry_hash"]
    first, second, _ = ledger._entries
    first.observation["observed"] = "synthetic-rewrite"
    first.observation_hash = content_digest(first.observation)
    second.previous_entry_hash = first.observation_hash
    assert ledger.verify()[0] is False
    assert ledger.get_all()[-1]["entry_hash"] == old_head


def test_rehashing_first_entry_and_relinking_second_is_insufficient():
    ledger = synthetic_ledger()
    first, second, _ = ledger._entries
    first.observation["observed"] = "synthetic-rewrite"
    first.observation_hash = content_digest(first.observation)
    # Independent construction of the documented commitment payload.
    first.entry_hash = content_digest({
        "schema_version": ENTRY_SCHEMA_VERSION, "sequence": 0,
        "previous_entry_hash": "0" * 64, "observation_hash": first.observation_hash,
    })
    second.previous_entry_hash = first.entry_hash
    assert ledger.verify()[0] is False


def test_truncation_is_not_claimed_as_detectable_without_checkpoint():
    ledger = synthetic_ledger()
    ledger._entries.pop()
    assert ledger.verify() == (True, [])
    ledger._entries.clear()
    assert ledger.verify() == (True, [])


def test_observation_hash_matches_single_snapshot():
    record = ObservationRecord(expected="synthetic", observed="synthetic", confidence=.9)
    entry = ObservationLedger().append(record)
    assert entry.observation_hash == content_digest(entry.observation) == record.content_hash()
    assert entry.entry_hash != entry.observation_hash
    assert entry.schema_version == ENTRY_SCHEMA_VERSION
