"""Typed result agreement, not truth or the safety of a code change.

can_promote is an advisory legacy flag, with no promotion side effect.
regression_detected denotes high-confidence mismatch, not version comparison.
O(Q)'s proposal decisions are outside this module.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from .observation import (
    ObservationRecord, ContradictionStatus, CONTRADICTION_CONFIDENCE_THRESHOLD, _summary,
)
from .serialization import snapshot, typed_equal


@dataclass
class EvaluationResult:
    observation_id: str
    correctness: bool
    confidence: float
    confidence_level: str
    contradiction_status: str
    epistemic_summary: str
    recommendation: str
    can_promote: bool = False
    regression_detected: bool = False
    metrics_summary: dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        return snapshot(vars(self))


class Evaluator:
    """Deterministic assessment of one validated, detached event snapshot."""

    PROMOTE_CONFIDENCE_THRESHOLD = 0.7
    REGRESSION_CONFIDENCE_THRESHOLD = CONTRADICTION_CONFIDENCE_THRESHOLD

    @staticmethod
    def evaluate(record: ObservationRecord) -> EvaluationResult:
        if type(record) is not ObservationRecord:
            raise TypeError("record must be an exact ObservationRecord")
        data = record.to_dict()
        complete = data["expected"] is not None and data["observed"] is not None
        correctness = complete and typed_equal(data["expected"], data["observed"])
        has_errors = bool(data["errors"])
        status = ContradictionStatus(data["contradiction_status"])
        regression_detected = status is ContradictionStatus.CONTRADICTORY
        can_promote = (correctness and not has_errors
                       and data["confidence"] >= Evaluator.PROMOTE_CONFIDENCE_THRESHOLD
                       and status is ContradictionStatus.CLEAR)
        if status is ContradictionStatus.INSUFFICIENT:
            recommendation = "Niewystarczające dane. Zbierz więcej dowodów przed decyzją."
        elif status is ContradictionStatus.CONTRADICTORY:
            recommendation = "Wykryto sprzeczność. Nie promuj zmiany; ewentualny rollback wymaga oddzielnej weryfikacji."
        elif status is ContradictionStatus.UNKNOWN:
            recommendation = "Poziom niepewności zbyt wysoki. Nie podejmuj decyzji."
        elif has_errors:
            recommendation = "Wynik zgodny, ale rekord zawiera błędy. Nie promuj zmiany."
        elif can_promote:
            recommendation = "Wynik zgodny. Można rozważyć promocję po niezależnej weryfikacji."
        else:
            recommendation = "Wynik zgodny, ale pewność nie osiąga progu promocji."
        hypothesis = None
        if complete and not correctness and data["confidence"] >= 0.3:
            hypothesis = "Rozbieżność między oczekiwanym a zaobserwowanym wynikiem. Zbadaj jej przyczynę."
        metrics_summary = {
            "correctness": correctness, "has_errors": has_errors,
            "error_count": len(data["errors"]), "regression_detected": regression_detected,
            "can_promote": can_promote, "improvement_hypothesis": hypothesis,
        }
        return EvaluationResult(
            observation_id=data["observation_id"], correctness=correctness,
            confidence=data["confidence"], confidence_level=data["confidence_level"],
            contradiction_status=status.value, epistemic_summary=_summary(data),
            recommendation=recommendation, can_promote=can_promote,
            regression_detected=regression_detected, metrics_summary=metrics_summary,
        )
