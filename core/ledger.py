"""In-memory typed hash chain with detached snapshots.

Verifies local consistency only. No independent detection of truncation, complete
history reconstruction or impersonation; no persistence. A trusted head/length
must be retained externally to detect rewriting. Private Python attributes are
not an isolation boundary.
"""
from __future__ import annotations

from dataclasses import dataclass
from threading import RLock

from .observation import ObservationRecord
from .serialization import content_digest, snapshot

ENTRY_SCHEMA_VERSION = "observation-ledger/1"
GENESIS_HASH = "0" * 64


def _entry_digest(schema_version, sequence, previous_entry_hash, observation_hash):
    return content_digest({"schema_version": schema_version, "sequence": sequence,
                           "previous_entry_hash": previous_entry_hash,
                           "observation_hash": observation_hash})


@dataclass
class LedgerEntry:
    observation: dict
    observation_hash: str
    entry_hash: str
    previous_entry_hash: str
    sequence: int
    schema_version: str = ENTRY_SCHEMA_VERSION

    @property
    def content_hash(self):
        """Legacy read alias for observation_hash, not the chain commitment."""
        return self.observation_hash

    @property
    def previous_hash(self):
        """Legacy read alias, now pointing to the preceding entry_hash."""
        return self.previous_entry_hash

    def to_dict(self):
        return snapshot(vars(self))


class ObservationLedger:
    """Serializes append/verify/export and owns independent snapshots."""

    def __init__(self):
        self._entries: list[LedgerEntry] = []
        self._lock = RLock()

    def append(self, record: ObservationRecord) -> LedgerEntry:
        if type(record) is not ObservationRecord:
            raise TypeError("record must be an exact ObservationRecord")
        observation = record.to_dict()
        observation_hash = content_digest(observation)
        with self._lock:
            sequence = len(self._entries)
            previous = self._entries[-1].entry_hash if self._entries else GENESIS_HASH
            entry = LedgerEntry(observation, observation_hash,
                                _entry_digest(ENTRY_SCHEMA_VERSION, sequence, previous, observation_hash),
                                previous, sequence)
            self._entries.append(entry)
            return LedgerEntry(**entry.to_dict())

    def verify(self) -> tuple[bool, list[str]]:
        errors = []
        previous = GENESIS_HASH
        with self._lock:
            for index, entry in enumerate(self._entries):
                if entry.schema_version != ENTRY_SCHEMA_VERSION:
                    errors.append(f"Unsupported schema at entry {index}")
                if type(entry.sequence) is not int or entry.sequence != index:
                    errors.append(f"Sequence mismatch at entry {index}")
                if entry.previous_entry_hash != previous:
                    errors.append(f"Previous entry hash mismatch at entry {index}")
                try:
                    observed_hash = content_digest(entry.observation)
                except (TypeError, ValueError):
                    errors.append(f"Invalid observation data at entry {index}")
                    return False, errors
                if entry.observation_hash != observed_hash:
                    errors.append(f"Observation hash mismatch at entry {index}")
                recomputed = _entry_digest(ENTRY_SCHEMA_VERSION, index, previous, observed_hash)
                if entry.entry_hash != recomputed:
                    errors.append(f"Entry hash mismatch at entry {index}")
                previous = recomputed
        return not errors, errors

    def get_all(self) -> list[dict]:
        """Detached entries using new unambiguous schema field names."""
        with self._lock:
            return [entry.to_dict() for entry in self._entries]

    def __len__(self) -> int:
        with self._lock:
            return len(self._entries)
