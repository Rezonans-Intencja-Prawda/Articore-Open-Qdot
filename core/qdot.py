"""Deeply immutable Q data and explicit experimental metric configuration.

No context capture, execution of rules, live-state collection or state storage.
All containers are immutable; accepted input lists are copied into tuples.
Python object immutability is not isolation from arbitrary same-process code.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

from .serialization import content_digest

QDOT_SCHEMA_VERSION = "qdot-state/1"
METRIC_ALGORITHM_VERSION = "oq-coordinate-metric/1"
UNIT_NORM_ABS_TOL = 1e-12
WEIGHT_SUM_ABS_TOL = 1e-12


def _finite_float(value) -> float:
    if type(value) is not int and type(value) is not float:
        raise TypeError("vector components and weights must be exact int/float, not bool")
    try:
        result = float(value)
    except OverflowError as error:
        raise ValueError("numeric value is outside the supported finite float domain") from error
    if not math.isfinite(result):
        raise ValueError("numeric values must be finite")
    return result


def _sequence(value) -> tuple:
    if type(value) is not list and type(value) is not tuple:
        raise TypeError("an exact list or tuple is required")
    return tuple(value)


def _vector(value, minimum: int = 1) -> tuple[float, ...]:
    result = tuple(_finite_float(component) for component in _sequence(value))
    if len(result) < minimum:
        raise ValueError(f"vector must contain at least {minimum} components")
    return result


def _unit_vector(value) -> tuple[float, ...]:
    result = _vector(value)
    if not math.isclose(math.hypot(*result), 1.0, rel_tol=0.0, abs_tol=UNIT_NORM_ABS_TOL):
        raise ValueError("intention must have L2 norm 1 within absolute tolerance 1e-12")
    return result


def _text(value) -> str:
    if type(value) is not str:
        raise TypeError("metadata must be an exact string")
    if not value.strip():
        raise ValueError("metadata strings must not be empty")
    return value


@dataclass(frozen=True, slots=True)
class MetricConfig:
    """Explicit i0 and weights; version binds algorithm and complete parameters.

    i0 has no implicit default. Its provenance and authority are outside Phase 1.
    Weights are experimental; they are not a policy for autonomous optimization.
    """

    reference_intention: tuple[float, ...]
    alpha: float = 0.4
    beta: float = 0.4
    gamma: float = 0.2
    metric_config_version: str = field(init=False)

    def __post_init__(self):
        object.__setattr__(self, "reference_intention", _unit_vector(self.reference_intention))
        weights = tuple(_finite_float(value) for value in (self.alpha, self.beta, self.gamma))
        if any(weight < 0.0 or weight > 1.0 + WEIGHT_SUM_ABS_TOL for weight in weights):
            raise ValueError("weights must be nonnegative and sum to 1")
        if not math.isclose(math.fsum(weights), 1.0, rel_tol=0.0, abs_tol=WEIGHT_SUM_ABS_TOL):
            raise ValueError("weight sum must be 1 within absolute tolerance 1e-12")
        for name, value in zip(("alpha", "beta", "gamma"), weights):
            object.__setattr__(self, name, value)
        identity = content_digest(self.to_dict())
        object.__setattr__(self, "metric_config_version", f"{METRIC_ALGORITHM_VERSION}:{identity}")

    def to_dict(self) -> dict:
        return {"algorithm_version": METRIC_ALGORITHM_VERSION,
                "reference_intention": self.reference_intention,
                "alpha": self.alpha, "beta": self.beta, "gamma": self.gamma,
                "unit_norm_abs_tol": UNIT_NORM_ABS_TOL,
                "weight_sum_abs_tol": WEIGHT_SUM_ABS_TOL}


@dataclass(frozen=True, slots=True)
class StateReference:
    """Opaque reference, not a recursive Q or a claim that the target exists."""

    state_id: str
    state_schema_version: str

    def __post_init__(self):
        _text(self.state_id)
        _text(self.state_schema_version)


@dataclass(frozen=True, slots=True)
class QdotState:
    """Q = (v, i, p, h, A), plus schema, content identity and metric context.

    v: finite, one-dimensional, at least two components, nonzero.
    i: unit vector with the explicit reference's dimension.
    p: nonempty finite assessments in [0,1], not independently verified truths.
    h: tuple of opaque immutable references, never recursively embedded states.
    A: ordered tuple of descriptive rule strings; no execution semantics.
    """

    cognitive_vector: tuple[float, ...]
    intention_vector: tuple[float, ...]
    truth_vector: tuple[float, ...]
    metric_config: MetricConfig
    history: tuple[StateReference, ...] = ()
    active_ruleset: tuple[str, ...] = ()
    schema_version: str = field(default=QDOT_SCHEMA_VERSION, init=False)
    state_id: str = field(init=False)

    def __post_init__(self):
        if type(self.metric_config) is not MetricConfig:
            raise TypeError("metric_config must be an exact MetricConfig")
        cognitive = _vector(self.cognitive_vector, minimum=2)
        if not any(component != 0.0 for component in cognitive):
            raise ValueError("zero cognitive vector is not a valid state")
        intention = _unit_vector(self.intention_vector)
        if len(intention) != len(self.metric_config.reference_intention):
            raise ValueError("intention and reference dimensions must match")
        truth = _vector(self.truth_vector)
        if any(component < 0.0 or component > 1.0 for component in truth):
            raise ValueError("truth assessments must be in [0, 1]")
        history = _sequence(self.history)
        if any(type(reference) is not StateReference for reference in history):
            raise TypeError("history must contain exact immutable StateReference values")
        rules = tuple(_text(rule) for rule in _sequence(self.active_ruleset))
        for name, value in (("cognitive_vector", cognitive), ("intention_vector", intention),
                            ("truth_vector", truth), ("history", history), ("active_ruleset", rules)):
            object.__setattr__(self, name, value)
        object.__setattr__(self, "state_id", "qdot-sha256:" + content_digest(self._content()))

    def _content(self) -> dict:
        return {"schema_version": self.schema_version,
                "cognitive_vector": self.cognitive_vector, "intention_vector": self.intention_vector,
                "truth_vector": self.truth_vector,
                "history": tuple((ref.state_id, ref.state_schema_version) for ref in self.history),
                "active_ruleset": self.active_ruleset,
                "metric_config_version": self.metric_config.metric_config_version,
                "metric_config": self.metric_config.to_dict()}

    def to_dict(self) -> dict:
        """Fresh dictionary; its nested containers are fresh or immutable."""
        return {"state_id": self.state_id, **self._content()}
