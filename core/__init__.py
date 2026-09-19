"""
ArtiCore Open Qdot — Rdzeń v0.4

Punkt wejścia do warstwy rdzeniowej systemu Articore.

Moduły:
- observation: ObservationRecord, ContradictionStatus, Provenance
- evaluation: Evaluator, EvaluationResult
- ledger: ObservationLedger (lokalna spójność łańcucha wpisów w pamięci)
"""

from .observation import (
    ObservationRecord,
    ContradictionStatus,
    ConfidenceLevel,
    Provenance,
)
from .evaluation import Evaluator, EvaluationResult
from .ledger import ObservationLedger, LedgerEntry
from .qdot import QdotState, StateReference, MetricConfig
from .self_observation import MetaObservation, observe_state, O

__version__ = "0.4.0"
__all__ = [
    "ObservationRecord",
    "ContradictionStatus",
    "ConfidenceLevel",
    "Provenance",
    "Evaluator",
    "EvaluationResult",
    "ObservationLedger",
    "LedgerEntry",
    "QdotState",
    "StateReference",
    "MetricConfig",
    "MetaObservation",
    "observe_state",
    "O",
]
