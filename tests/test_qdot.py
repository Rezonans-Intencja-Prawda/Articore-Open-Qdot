"""All states and reference vectors in this module are explicitly synthetic."""
from dataclasses import FrozenInstanceError, replace
import math

import pytest

from core import MetricConfig, MetaObservation, O, QdotState, StateReference, observe_state
from core.qdot import METRIC_ALGORITHM_VERSION, QDOT_SCHEMA_VERSION


def synthetic_state(**changes):
    data = dict(cognitive_vector=(1.0, 0.0), intention_vector=(1.0, 0.0),
                truth_vector=(1.0,), metric_config=MetricConfig((1.0, 0.0)),
                active_ruleset=("synthetic descriptive rule",))
    data.update(changes)
    return QdotState(**data)


def test_valid_state_and_pure_direct_observation():
    state = synthetic_state()
    before = state.to_dict()
    result = O(state)
    assert isinstance(result, MetaObservation)
    assert result.resonance == 1.0
    assert result.alignment == 1.0
    assert result.truth_grounding == 1.0
    assert result.entropy == result.normalized_entropy == 0.0
    assert result.reflection_depth == 0
    assert result.state_id == state.state_id
    assert result.state_schema_version == QDOT_SCHEMA_VERSION
    assert result.metric_config_version == state.metric_config.metric_config_version
    assert state.to_dict() == before
    assert O(state) == result
    assert observe_state is O


@pytest.mark.parametrize("vector", [(), (1.0,), (0.0, 0.0), (-0.0, 0.0),
                                     (math.nan, 1), (math.inf, 1), (-math.inf, 1)])
def test_invalid_cognitive_vector_rejected(vector):
    with pytest.raises(ValueError):
        synthetic_state(cognitive_vector=vector)


@pytest.mark.parametrize("vector", [(), (-.1,), (1.1,), (math.nan,), (math.inf,), (-math.inf,)])
def test_invalid_truth_vector_rejected(vector):
    with pytest.raises(ValueError):
        synthetic_state(truth_vector=vector)


@pytest.mark.parametrize("vector", [(), (0.0, 0.0), (1.0, 1.0), (math.nan, 0),
                                     (math.inf, 0), (1.0, 0.0, 0.0), (1.000001, 0)])
def test_invalid_intention_rejected(vector):
    with pytest.raises(ValueError):
        synthetic_state(intention_vector=vector)


@pytest.mark.parametrize("reference", [(), (0.0, 0.0), (1.0, 1.0), (math.nan, 0), (math.inf, 0)])
def test_invalid_reference_rejected(reference):
    with pytest.raises(ValueError):
        MetricConfig(reference)


@pytest.mark.parametrize("weights", [(-.1, .9, .2), (.5, .5, .5), (0, 0, 0),
                                      (math.nan, .4, .2), (math.inf, 0, 0)])
def test_invalid_weights_rejected(weights):
    with pytest.raises(ValueError):
        MetricConfig((1.0, 0.0), *weights)


@pytest.mark.parametrize("field,value", [
    ("cognitive_vector", [[1], [0]]), ("cognitive_vector", [True, 0]),
    ("cognitive_vector", "10"), ("truth_vector", [True]),
    ("intention_vector", ["1", "0"]), ("history", [{}]),
    ("active_ruleset", [object()]), ("metric_config", {}),
])
def test_unsupported_shapes_and_types_rejected(field, value):
    with pytest.raises(TypeError):
        synthetic_state(**{field: value})


def test_no_aliases_to_mutable_input_containers():
    v, i, p, i0 = [1.0, 0.0], [1.0, 0.0], [1.0], [1.0, 0.0]
    history = [StateReference("synthetic-previous", QDOT_SCHEMA_VERSION)]
    rules = ["synthetic descriptive rule"]
    config = MetricConfig(i0)
    state = QdotState(v, i, p, config, history, rules)
    before = O(state)
    for source in (v, i, p, i0, history, rules):
        source.clear()
    assert O(state) == before
    assert state.history[0].state_id == "synthetic-previous"
    assert state.active_ruleset == ("synthetic descriptive rule",)
    assert config.reference_intention == (1.0, 0.0)


def test_deep_immutability_and_detached_export():
    state = synthetic_state(history=[StateReference("synthetic-previous", QDOT_SCHEMA_VERSION)])
    result = O(state)
    with pytest.raises(FrozenInstanceError):
        state.cognitive_vector = (0.0, 1.0)
    with pytest.raises(TypeError):
        state.cognitive_vector[0] = 0.0
    with pytest.raises(FrozenInstanceError):
        state.metric_config.alpha = 1.0
    with pytest.raises(FrozenInstanceError):
        state.history[0].state_id = "changed"
    with pytest.raises(FrozenInstanceError):
        result.resonance = 0.0
    exported = state.to_dict()
    exported["metric_config"]["alpha"] = 9
    exported["active_ruleset"] = ("changed",)
    assert O(state) == result


def test_equal_states_have_deterministic_identity_and_observation():
    first, second = synthetic_state(), synthetic_state()
    assert first == second
    assert first.state_id == second.state_id
    assert O(first) == O(second)
    assert replace(first, truth_vector=(.5,)).state_id != first.state_id


def test_config_version_binds_weights_and_reference():
    config = MetricConfig((1.0, 0.0))
    assert config.metric_config_version.startswith(METRIC_ALGORITHM_VERSION + ":")
    assert MetricConfig([1, 0]).metric_config_version == config.metric_config_version
    changed = MetricConfig((1, 0), alpha=.5, beta=.3, gamma=.2)
    rotated = MetricConfig((0, 1))
    assert len({c.metric_config_version for c in (config, changed, rotated)}) == 3
    assert O(synthetic_state(metric_config=changed)).metric_config_version == changed.metric_config_version


def test_opposite_intention_clips_alignment_to_zero():
    result = O(synthetic_state(intention_vector=(-1.0, 0.0)))
    assert result.alignment == 0.0
    assert result.resonance == pytest.approx(.6)


def test_uniform_and_concentrated_cognitive_vectors():
    uniform = O(synthetic_state(cognitive_vector=(1, 1, 1, 1)))
    concentrated = O(synthetic_state(cognitive_vector=(0, -2, 0, 0)))
    assert uniform.entropy == pytest.approx(math.log(4))
    assert uniform.normalized_entropy == pytest.approx(1)
    assert uniform.resonance == pytest.approx(.8)
    assert concentrated.entropy == 0
    assert concentrated.resonance == 1
    # Zero cannot receive a score because it cannot be constructed as valid Q.
    with pytest.raises(ValueError):
        synthetic_state(cognitive_vector=(0, 0, 0, 0))


def test_truth_grounding_is_mean_of_supplied_assessments():
    result = O(synthetic_state(truth_vector=(0, .25, .75, 1)))
    assert result.truth_grounding == .5
    assert result.resonance == pytest.approx(.8)


@pytest.mark.parametrize("magnitude", [5e-324, 1e-300, 1.0, 1e300, 1.7976931348623157e308])
def test_entropy_normalization_handles_extreme_finite_scale(magnitude):
    result = O(synthetic_state(cognitive_vector=(magnitude, magnitude)))
    assert math.isfinite(result.resonance)
    assert result.normalized_entropy == pytest.approx(1)
    assert result.resonance == pytest.approx(.8)


def test_full_states_cannot_be_recursively_embedded_in_history():
    state = synthetic_state()
    with pytest.raises(TypeError):
        synthetic_state(history=(state,))


def test_observation_requires_qdot_state_not_event_record():
    from core import ObservationRecord
    with pytest.raises(TypeError):
        O(ObservationRecord(task="synthetic event"))
