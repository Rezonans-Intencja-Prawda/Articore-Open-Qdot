"""Seeded property checks and adversarial tests on synthetic data only.

Generation uses the standard library: 600 Q examples across six seeds.
These checks are reproducible finite experiments, not proofs or calibration.
"""
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
import math
import random

import pytest

from core import MetricConfig, O, ObservationLedger, ObservationRecord, QdotState
from core.qdot import UNIT_NORM_ABS_TOL, WEIGHT_SUM_ABS_TOL
from core.serialization import MAX_VALUE_DEPTH, canonical_bytes, content_digest, snapshot


def synthetic_q(v=(1.0, 0.0), p=(1.0,)):
    return QdotState(v, (1.0, 0.0), p, MetricConfig((1.0, 0.0)),
                     active_ruleset=("synthetic invariant fixture",))


@pytest.mark.parametrize("seed", [0, 1, 17, 42, 1729, 65537])
def test_generated_metric_range_determinism_and_symmetries(seed):
    rng = random.Random(seed)
    for _ in range(100):
        dimension = rng.randint(2, 32)
        magnitude = 10.0 ** rng.uniform(-280, 280)
        v = tuple(rng.uniform(-1, 1) * magnitude for _ in range(dimension))
        i_dimension = rng.randint(1, 12)
        def unit():
            raw = tuple(rng.uniform(-1, 1) for _ in range(i_dimension))
            norm = math.hypot(*raw)
            return tuple(value / norm for value in raw)
        weights = [rng.random() for _ in range(3)]
        weights = [weight / math.fsum(weights) for weight in weights]
        config = MetricConfig(unit(), *weights)
        p = tuple(rng.random() for _ in range(rng.randint(1, 32)))
        state = QdotState(v, unit(), p, config,
                          active_ruleset=("synthetic generated fixture",))
        before = state.to_dict()
        result = O(state)
        assert all(math.isfinite(value) for value in (
            result.resonance, result.entropy, result.normalized_entropy,
            result.alignment, result.truth_grounding))
        assert 0 <= result.resonance <= 1
        assert 0 <= result.normalized_entropy <= 1
        assert 0 <= result.alignment <= 1
        assert 0 <= result.truth_grounding <= 1
        assert O(state) == result and state.to_dict() == before
        transformed = replace(state, cognitive_vector=tuple(-8 * x for x in reversed(v)),
                              truth_vector=tuple(reversed(p)))
        other = O(transformed)
        assert other.normalized_entropy == pytest.approx(result.normalized_entropy, abs=1e-14)
        assert other.truth_grounding == pytest.approx(result.truth_grounding, abs=1e-14)
        assert other.resonance == pytest.approx(result.resonance, abs=1e-14)


@pytest.mark.parametrize("weights,expected", [((1, 0, 0), 1), ((0, 1, 0), .5), ((0, 0, 1), 0)])
def test_weight_vertices_match_independent_analytic_components(weights, expected):
    state = synthetic_q(v=(1, 1), p=(0, 1))
    state = replace(state, metric_config=MetricConfig((1, 0), *weights))
    assert O(state).resonance == pytest.approx(expected)


def test_absolute_tolerances_accept_roundoff_and_reject_real_drift():
    accepted = 1 + UNIT_NORM_ABS_TOL / 2
    state = replace(synthetic_q(), intention_vector=(accepted, 0))
    assert 0 <= O(state).resonance <= 1
    with pytest.raises(ValueError):
        replace(state, intention_vector=(1 + 2 * UNIT_NORM_ABS_TOL, 0))
    config = MetricConfig((1, 0), 1 + WEIGHT_SUM_ABS_TOL / 2, 0, 0)
    assert O(replace(synthetic_q(), metric_config=config)).resonance == 1
    with pytest.raises(ValueError):
        MetricConfig((1, 0), 1 + 2 * WEIGHT_SUM_ABS_TOL, 0, 0)


def test_alignment_does_not_claim_to_fix_the_whole_intention_geometry():
    config = MetricConfig((1, 0, 0))
    first = QdotState((1, 0), (.5, math.sqrt(3) / 2, 0), (1,), config)
    second = replace(first, intention_vector=(.5, -math.sqrt(3) / 2, 0))
    assert first.state_id != second.state_id
    assert O(first).alignment == O(second).alignment == .5
    assert O(first).resonance == O(second).resonance


def test_operator_does_not_use_io_clocks_randomness_or_ledger(monkeypatch):
    import builtins
    import pathlib
    import time
    state = synthetic_q()
    baseline = O(state)
    def forbidden(*args, **kwargs):
        raise AssertionError("pure observation attempted a side effect")
    with monkeypatch.context() as guard:
        guard.setattr(builtins, "open", forbidden)
        guard.setattr(pathlib.Path, "open", forbidden)
        guard.setattr(time, "time", forbidden)
        guard.setattr(random, "random", forbidden)
        guard.setattr(ObservationLedger, "append", forbidden)
        result = O(state)
    assert result == baseline


def test_concurrent_append_produces_one_consistent_chain():
    ledger = ObservationLedger()
    def append(index):
        ledger.append(ObservationRecord(task=f"synthetic-thread-{index}", expected=index,
                                       observed=index, confidence=.9))
    with ThreadPoolExecutor(max_workers=4) as executor:
        list(executor.map(append, range(40)))
    entries = ledger.get_all()
    assert [entry["sequence"] for entry in entries] == list(range(40))
    assert {entry["observation"]["observed"] for entry in entries} == set(range(40))
    assert ledger.verify() == (True, [])


def test_complete_history_rewrite_is_consistent_but_changes_trusted_head():
    ledger = ObservationLedger()
    for index in range(3):
        ledger.append(ObservationRecord(expected=index, observed=index, confidence=.9))
    original_head = ledger.get_all()[-1]["entry_hash"]
    ledger._entries[0].observation["task"] = "synthetic rewritten history"
    previous = "0" * 64
    for entry in ledger._entries:
        entry.observation_hash = content_digest(entry.observation)
        entry.previous_entry_hash = previous
        entry.entry_hash = content_digest({
            "schema_version": entry.schema_version, "sequence": entry.sequence,
            "previous_entry_hash": previous, "observation_hash": entry.observation_hash,
        })
        previous = entry.entry_hash
    assert ledger.verify() == (True, [])  # local consistency is not authenticity
    assert previous != original_head


@pytest.mark.parametrize("value", [float("nan"), float("inf"), -float("inf")])
def test_nested_nonfinite_data_rejected_before_hashing(value):
    with pytest.raises(ValueError):
        canonical_bytes({"synthetic": [value]})


def test_excessively_deep_data_is_rejected_explicitly():
    value = 1
    for _ in range(MAX_VALUE_DEPTH + 1):
        value = [value]
    with pytest.raises(ValueError, match="nesting"):
        canonical_bytes(value)


def test_custom_sequence_and_numeric_hooks_are_not_used():
    calls = []
    class ArrayLike:
        def __iter__(self):
            calls.append("iter")
            return iter((1, 0))
        def __float__(self):
            calls.append("float")
            return 1.0
    class ListSubclass(list):
        def __iter__(self):
            calls.append("subclass iterator")
            return super().__iter__()
    for value in (ArrayLike(), ListSubclass([1, 0])):
        with pytest.raises(TypeError):
            synthetic_q(v=value)
    with pytest.raises(TypeError):
        synthetic_q(v=(ArrayLike(), 0))
    assert calls == []


def test_large_integer_encoding_does_not_depend_on_decimal_digit_limits():
    value = 1 << 20_000
    assert snapshot(value) == value
    assert content_digest(value) != content_digest(-value)


def test_truth_mean_preserves_representable_subnormal_values():
    minimum = math.nextafter(0.0, 1.0)
    result = O(synthetic_q(p=(minimum, minimum)))
    assert result.truth_grounding == minimum
