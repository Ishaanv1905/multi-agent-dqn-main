from __future__ import annotations

import numpy as np

from config import (
    ACTION_DECREASE,
    ACTION_INCREASE,
    ACTION_MAINTAIN,
    AGENT_IDS,
    LATENCY_SLA_MS,
    QUEUE_SLA,
    TARGET_CPU_HIGH,
    TARGET_CPU_LOW,
)


class ThresholdAutoscalerPolicy:
    """Rule-based baseline used for RL-vs-threshold comparison."""

    def act(self, observations: dict[str, np.ndarray], training: bool = False) -> dict[str, int]:
        state = next(iter(observations.values()))
        cpu = state[0] * 100.0
        request_rate = state[3] * 800.0
        queue = state[4] * 500.0
        latency = state[5] * 2000.0
        replicas = max(1.0, state[6] * 8.0)
        predicted_rate = state[7] * 800.0

        overloaded = cpu > TARGET_CPU_HIGH or latency > LATENCY_SLA_MS or queue > QUEUE_SLA
        incoming_spike = predicted_rate > request_rate * 1.18 and cpu > 55.0
        underused = cpu < TARGET_CPU_LOW and latency < LATENCY_SLA_MS * 0.65 and queue < QUEUE_SLA * 0.35 and replicas > 1

        if overloaded or incoming_spike:
            scheduler_action = ACTION_INCREASE
        elif underused:
            scheduler_action = ACTION_DECREASE
        else:
            scheduler_action = ACTION_MAINTAIN

        actions = {agent_id: ACTION_MAINTAIN for agent_id in AGENT_IDS}
        actions["cpu"] = ACTION_INCREASE if cpu > TARGET_CPU_HIGH else ACTION_DECREASE if cpu < TARGET_CPU_LOW else ACTION_MAINTAIN
        actions["memory"] = scheduler_action
        actions["network"] = scheduler_action
        actions["scheduler"] = scheduler_action
        return actions

