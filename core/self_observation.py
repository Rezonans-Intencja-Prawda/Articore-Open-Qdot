"""Pure O: QdotState -> MetaObservation, with no execution or decision policy."""
from __future__ import annotations

import math
from dataclasses import dataclass

from .qdot import QdotState


@dataclass(frozen=True, slots=True)
class MetaObservation:
    state_id: str
    state_schema_version: str
    resonance: float
    entropy: float
    normalized_entropy: float
    alignment: float
    truth_grounding: float
    reflection_depth: int
    metric_config_version: str


def observe_state(state: QdotState) -> MetaObservation:
    """Observe one validated Q without clocks, randomness, I/O or state mutation.

    Entropy is Shannon entropy (natural log, nats) of absolute coordinates;
    it is not established semantic entropy. Max-scaling avoids overflow in the
    L1 normalization without adding epsilon or probability mass to zero terms.
    Output clipping handles floating-point rounding at the documented bounds.
    """
    if type(state) is not QdotState:
        raise TypeError("O requires an exact validated QdotState")
    config = state.metric_config
    scale = max(abs(value) for value in state.cognitive_vector)
    scaled = tuple(abs(value) / scale for value in state.cognitive_vector)
    denominator = math.fsum(scaled)
    probabilities = tuple(value / denominator for value in scaled)
    entropy = math.fsum(-probability * math.log(probability)
                        for probability in probabilities if probability > 0.0)
    normalized_entropy = min(1.0, max(0.0, entropy / math.log(len(probabilities))))
    dot = math.fsum(value * reference for value, reference
                    in zip(state.intention_vector, config.reference_intention))
    alignment = min(1.0, max(0.0, dot))
    truth_grounding = math.fsum(value / len(state.truth_vector) for value in state.truth_vector)
    resonance = math.fsum((config.alpha * alignment, config.beta * truth_grounding,
                           config.gamma * (1.0 - normalized_entropy)))
    # Validated weights may differ from a unit sum by at most 1e-12.
    resonance = min(1.0, max(0.0, resonance))
    return MetaObservation(
        state_id=state.state_id, state_schema_version=state.schema_version,
        resonance=resonance, entropy=entropy, normalized_entropy=normalized_entropy,
        alignment=alignment, truth_grounding=truth_grounding, reflection_depth=0,
        metric_config_version=config.metric_config_version,
    )


# One implementation, with the mathematical name as an alias.
O = observe_state
