"""Validated event observations with dynamically derived status.

An ObservationRecord is not a QdotState. Caller-supplied confidence and provenance
are not calibrated or authenticated here. Records remain editable; their exports
are detached snapshots. Concurrent caller mutation of a record is unsupported.
"""
from __future__ import annotations

import datetime
import math
import uuid
from dataclasses import dataclass, field
from enum import Enum
from typing import Any

from .serialization import content_digest, snapshot, typed_equal

CONTRADICTION_CONFIDENCE_THRESHOLD = 0.6


class ContradictionStatus(Enum):
    CLEAR = "brak_sprzecznosci"
    CONTRADICTORY = "wykryto_sprzecznosc"
    UNKNOWN = "niepewne_dane"
    INSUFFICIENT = "niewystarczajace_dane"


class ConfidenceLevel(Enum):
    HIGH = "wysoka"       # (0.8, 1]
    MEDIUM = "srednia"    # [0.3, 0.8]
    LOW = "niska"         # [0, 0.3)


def _confidence(value) -> float:
    if type(value) is not int and type(value) is not float:
        raise TypeError("confidence must be an exact int or float, not bool")
    if not 0 <= value <= 1 or not math.isfinite(value):
        raise ValueError("confidence must be finite and in [0, 1]")
    return float(value)


def _confidence_level(confidence: float) -> ConfidenceLevel:
    if confidence > 0.8:
        return ConfidenceLevel.HIGH
    if confidence >= 0.3:
        return ConfidenceLevel.MEDIUM
    return ConfidenceLevel.LOW


def _contradiction(expected, observed, confidence: float) -> ContradictionStatus:
    if expected is None or observed is None or confidence < 0.15:
        return ContradictionStatus.INSUFFICIENT
    if confidence < 0.3:
        return ContradictionStatus.UNKNOWN
    if not typed_equal(expected, observed):
        if confidence >= CONTRADICTION_CONFIDENCE_THRESHOLD:
            return ContradictionStatus.CONTRADICTORY
        return ContradictionStatus.UNKNOWN
    return ContradictionStatus.CLEAR


def _summary(data: dict) -> str:
    status = ContradictionStatus(data["contradiction_status"])
    if status is ContradictionStatus.INSUFFICIENT:
        return "Nie mam wystarczających danych do rozstrzygnięcia."
    if status is ContradictionStatus.CONTRADICTORY:
        return "Dane są sprzeczne — oczekiwany wynik różni się od rzeczywistego przy wysokiej pewności."
    if status is ContradictionStatus.UNKNOWN:
        return "Nie wiem — dane lub poziom pewności nie pozwalają rozstrzygnąć."
    return "Wiem wyłącznie, że wynik jest zgodny z oczekiwaniami w przyjętym kontrakcie porównania."


@dataclass(frozen=True, slots=True)
class Provenance:
    """Caller-supplied metadata, with no guarantee of authenticity or evidence."""

    source: str = "unknown"
    source_type: str = "instance"
    timestamp: str = field(default_factory=lambda: datetime.datetime.now(datetime.timezone.utc).isoformat())
    context_hash: str | None = None

    def __post_init__(self):
        if any(type(value) is not str for value in (self.source, self.source_type, self.timestamp)):
            raise TypeError("provenance text fields must be exact strings")
        if self.context_hash is not None and type(self.context_hash) is not str:
            raise TypeError("context_hash must be a string or None")

    def to_dict(self) -> dict:
        return {"source": self.source, "source_type": self.source_type,
                "timestamp": self.timestamp, "context_hash": self.context_hash}


@dataclass
class ObservationRecord:
    """A single event; top-level None means missing data for promotion.

    See serialization.py for the supported value domain. Derived fields are
    read-only properties. Mutable inputs are validated again when consumed.
    state_version is a legacy caller label, not the Qdot schema version.
    """

    observation_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    task: str = ""
    expected: Any = None
    observed: Any = None
    confidence: float = 0.0
    provenance: Provenance = field(default_factory=Provenance)
    errors: list = field(default_factory=list)
    metrics: dict = field(default_factory=dict)
    state_version: str = "v0.3"
    timestamp: str = field(default_factory=lambda: datetime.datetime.now(datetime.timezone.utc).isoformat())

    def __setattr__(self, name, value):
        if name == "confidence":
            value = _confidence(value)
        super().__setattr__(name, value)

    def __post_init__(self):
        self.to_dict()

    @property
    def confidence_level(self) -> ConfidenceLevel:
        return _confidence_level(_confidence(self.confidence))

    @property
    def contradiction_status(self) -> ContradictionStatus:
        return ContradictionStatus(self.to_dict()["contradiction_status"])

    def to_dict(self) -> dict:
        if type(self.provenance) is not Provenance:
            raise TypeError("provenance must be an exact Provenance")
        if any(type(value) is not str for value in (self.observation_id, self.task, self.state_version, self.timestamp)):
            raise TypeError("record metadata must contain exact strings")
        if type(self.errors) is not list or any(type(error) is not str for error in self.errors):
            raise TypeError("errors must be a list of exact strings")
        if type(self.metrics) is not dict:
            raise TypeError("metrics must be an exact dictionary")
        data = snapshot({
            "observation_id": self.observation_id, "task": self.task,
            "expected": self.expected, "observed": self.observed,
            "confidence": _confidence(self.confidence), "provenance": self.provenance.to_dict(),
            "errors": self.errors, "metrics": self.metrics,
            "state_version": self.state_version, "timestamp": self.timestamp,
        })
        data["confidence_level"] = _confidence_level(data["confidence"]).value
        data["contradiction_status"] = _contradiction(data["expected"], data["observed"], data["confidence"]).value
        return data

    def content_hash(self) -> str:
        return content_digest(self.to_dict())

    def epistemic_summary(self) -> str:
        return _summary(self.to_dict())
