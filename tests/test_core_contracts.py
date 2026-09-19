"""Synthetic regressions for the audit's concrete counterexamples."""
import datetime
import math

import pytest

from core import ConfidenceLevel, ContradictionStatus as S, Evaluator, ObservationRecord
from core.serialization import canonical_bytes, content_digest, snapshot, typed_equal


@pytest.mark.parametrize("confidence", [float("nan"), float("inf"), -float("inf"),
                                      -0.01, 1.01, math.nextafter(0.0, -math.inf),
                                      math.nextafter(1.0, math.inf)])
def test_invalid_confidence_rejected_on_construction_and_assignment(confidence):
    with pytest.raises(ValueError):
        ObservationRecord(confidence=confidence)
    record = ObservationRecord(confidence=0.5)
    with pytest.raises(ValueError):
        record.confidence = confidence
    assert record.confidence == 0.5


@pytest.mark.parametrize("value", [True, "0.9", None, object()])
def test_confidence_rejects_unsupported_types(value):
    with pytest.raises(TypeError):
        ObservationRecord(confidence=value)


@pytest.mark.parametrize("expected,observed", [(None, None), (None, 1), (1, None)])
def test_missing_results_never_promote(expected, observed):
    record = ObservationRecord(expected=expected, observed=observed, confidence=0.9)
    result = Evaluator.evaluate(record)
    assert record.contradiction_status is S.INSUFFICIENT
    assert result.correctness is False
    assert result.can_promote is False
    assert result.regression_detected is False
    assert result.metrics_summary["improvement_hypothesis"] is None


@pytest.mark.parametrize("confidence,status", [
    (0, S.INSUFFICIENT), (math.nextafter(.15, 0), S.INSUFFICIENT),
    (.15, S.UNKNOWN), (math.nextafter(.3, 0), S.UNKNOWN), (.3, S.UNKNOWN),
    (math.nextafter(.6, 0), S.UNKNOWN), (.6, S.CONTRADICTORY),
    (math.nextafter(.6, 1), S.CONTRADICTORY), (1, S.CONTRADICTORY),
])
def test_mismatch_boundary_contract(confidence, status):
    record = ObservationRecord(expected="synthetic-a", observed="synthetic-b", confidence=confidence)
    result = Evaluator.evaluate(record)
    assert record.contradiction_status is status
    assert result.regression_detected is (status is S.CONTRADICTORY)
    assert result.can_promote is False


@pytest.mark.parametrize("confidence,status,promote,level", [
    (0, S.INSUFFICIENT, False, ConfidenceLevel.LOW),
    (.15, S.UNKNOWN, False, ConfidenceLevel.LOW),
    (.3, S.CLEAR, False, ConfidenceLevel.MEDIUM),
    (math.nextafter(.7, 0), S.CLEAR, False, ConfidenceLevel.MEDIUM),
    (.7, S.CLEAR, True, ConfidenceLevel.MEDIUM),
    (.8, S.CLEAR, True, ConfidenceLevel.MEDIUM),
    (math.nextafter(.8, 1), S.CLEAR, True, ConfidenceLevel.HIGH),
    (1, S.CLEAR, True, ConfidenceLevel.HIGH),
])
def test_matching_boundary_contract(confidence, status, promote, level):
    record = ObservationRecord(expected="synthetic", observed="synthetic", confidence=confidence)
    assert record.contradiction_status is status
    assert record.confidence_level is level
    assert Evaluator.evaluate(record).can_promote is promote


def test_derived_status_updates_after_mutation():
    record = ObservationRecord(expected=1, observed=1, confidence=.9)
    record.confidence = .1
    assert record.confidence_level is ConfidenceLevel.LOW
    assert record.contradiction_status is S.INSUFFICIENT
    assert "Wiem" not in record.epistemic_summary()
    record.confidence = .6
    record.observed = 2
    assert record.contradiction_status is S.CONTRADICTORY
    assert Evaluator.evaluate(record).regression_detected


def test_agreement_with_errors_has_accurate_recommendation():
    result = Evaluator.evaluate(ObservationRecord(expected=1, observed=1, confidence=.9, errors=["synthetic-error"]))
    assert result.correctness and not result.can_promote
    assert "zgodny" in result.recommendation and "błędy" in result.recommendation


@pytest.mark.parametrize("left,right", [(True, 1), (1, 1.0), ([1], (1,)),
    ({"x": True}, {"x": 1}), (0.0, -0.0), (datetime.date(2026, 1, 1), "2026-01-01")])
def test_distinct_types_do_not_collapse(left, right):
    assert canonical_bytes(left) != canonical_bytes(right)
    assert content_digest(left) != content_digest(right)
    result = Evaluator.evaluate(ObservationRecord(expected=left, observed=right, confidence=.9))
    assert result.correctness is False and result.can_promote is False


def test_custom_hooks_are_never_executed():
    calls = []
    class Hostile:
        def __eq__(self, other):
            calls.append("eq")
            raise AssertionError("custom equality ran")
        def __str__(self):
            calls.append("str")
            raise AssertionError("custom string conversion ran")
        def __iter__(self):
            calls.append("iter")
            raise AssertionError("custom iterator ran")
    value = Hostile()
    with pytest.raises(TypeError):
        ObservationRecord(expected=value, observed=value, confidence=.9)
    with pytest.raises(TypeError):
        canonical_bytes(value)
    record = ObservationRecord(expected=1, observed=1, confidence=.9)
    record.metrics["hostile"] = value
    with pytest.raises(TypeError):
        Evaluator.evaluate(record)
    assert calls == []


def test_canonical_mapping_order_and_detached_exports():
    left = {"b": [1, {"date": datetime.date(2026, 1, 1)}], "a": (None, False)}
    right = {"a": (None, False), "b": [1, {"date": datetime.date(2026, 1, 1)}]}
    assert typed_equal(left, right)
    copied = snapshot(left)
    copied["b"][1]["date"] = "changed"
    assert left["b"][1]["date"] == datetime.date(2026, 1, 1)


def test_cycles_and_unsupported_keys_rejected():
    cycle = []
    cycle.append(cycle)
    with pytest.raises(ValueError):
        canonical_bytes(cycle)
    with pytest.raises(TypeError):
        canonical_bytes({1: "not a string key"})


def test_semantically_identical_records_have_identical_hashes():
    record = ObservationRecord(expected={"synthetic": [1]}, observed={"synthetic": [1]}, confidence=.9)
    from dataclasses import replace
    twin = replace(record)
    assert record.content_hash() == twin.content_hash()
    assert record.to_dict() == twin.to_dict()


def test_rejection_does_not_compare_custom_metaclasses():
    calls = []
    class Meta(type):
        def __eq__(cls, other):
            calls.append("metaclass equality")
            raise AssertionError("type validation invoked user equality")
    class Unsupported(metaclass=Meta):
        pass
    value = Unsupported()
    with pytest.raises(TypeError):
        canonical_bytes(value)
    with pytest.raises(TypeError):
        ObservationRecord(confidence=value)
    assert calls == []
