from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from config import (
    ACTION_DECREASE,
    ACTION_INCREASE,
    AGENT_IDS,
    DEFAULT_REPLICAS,
    MAX_REPLICAS,
    MIN_REPLICAS,
    STATE_FEATURES,
)
from environment.reward_engine import agent_rewards, shared_reward
from metrics.provider import MetricsProvider


@dataclass
class StepResult:
    observations: dict[str, np.ndarray]
    rewards: dict[str, float]
    done: bool
    info: dict[str, float]


class AutoscalingEnvironment:
    def __init__(self, metrics_provider: MetricsProvider, max_steps: int = 220) -> None:
        self.metrics_provider = metrics_provider
        self.max_steps = max_steps
        self.step_index = 0
        self.replica_count = DEFAULT_REPLICAS
        self.last_metrics: dict[str, float] | None = None

    @property
    def state_dim(self) -> int:
        return len(STATE_FEATURES)

    def reset(self) -> dict[str, np.ndarray]:
        self.step_index = 0
        self.replica_count = DEFAULT_REPLICAS
        self.metrics_provider.reset()
        self.last_metrics = self._with_replica_effects(self.metrics_provider.sample(), 0)
        return self._observations(self.last_metrics)

    def step(self, actions: dict[str, int]) -> StepResult:
        if self.last_metrics is None:
            raise RuntimeError("reset() must be called before step().")

        previous = self.last_metrics
        replica_delta = self._resolve_replica_delta(actions)
        self.replica_count = int(np.clip(self.replica_count + replica_delta, MIN_REPLICAS, MAX_REPLICAS))

        live_metrics = self.metrics_provider.sample()
        current = self._with_replica_effects(live_metrics, replica_delta)
        reward = shared_reward(previous, current, replica_delta)
        rewards = agent_rewards(reward, actions, current)

        self.last_metrics = current
        self.step_index += 1
        done = self.step_index >= self.max_steps
        return StepResult(self._observations(current), rewards, done, current)

    def _resolve_replica_delta(self, actions: dict[str, int]) -> int:
        votes = sum(1 for action in actions.values() if action == ACTION_INCREASE)
        down_votes = sum(1 for action in actions.values() if action == ACTION_DECREASE)
        scheduler_action = actions.get("scheduler", 1)
        if scheduler_action == ACTION_INCREASE or votes >= 3:
            return 1
        if scheduler_action == ACTION_DECREASE and down_votes >= 2:
            return -1
        return 0

    def _with_replica_effects(self, raw: dict[str, float], replica_delta: int) -> dict[str, float]:
        metrics = dict(raw)
        replicas = max(MIN_REPLICAS, self.replica_count)
        demand_per_replica = metrics["request_rate"] / replicas
        capacity = 90.0
        pressure = min(2.5, demand_per_replica / capacity)

        metrics["cpu_util"] = float(np.clip(max(metrics["cpu_util"], pressure * 68.0), 1.0, 100.0))
        metrics["memory_util"] = float(np.clip(max(metrics["memory_util"], 28.0 + pressure * 35.0), 1.0, 100.0))
        metrics["network_util"] = float(np.clip(max(metrics["network_util"], pressure * 58.0), 1.0, 100.0))
        queue_growth = max(0.0, metrics["request_rate"] - replicas * capacity) / 8.0
        relief = max(0, replica_delta) * 12.0
        metrics["queue_size"] = float(np.clip(metrics["queue_size"] + queue_growth - relief, 0.0, 500.0))
        metrics["latency_ms"] = float(np.clip(metrics["latency_ms"] + pressure * 45.0 + metrics["queue_size"] * 1.8, 20.0, 2000.0))
        metrics["replica_count"] = float(replicas)
        return metrics

    def _observations(self, metrics: dict[str, float]) -> dict[str, np.ndarray]:
        vector = np.array([metrics[name] for name in STATE_FEATURES], dtype=np.float64)
        scale = np.array([100.0, 100.0, 100.0, 800.0, 500.0, 2000.0, MAX_REPLICAS, 800.0], dtype=np.float64)
        normalized = np.clip(vector / scale, 0.0, 1.5)
        return {agent_id: normalized.copy() for agent_id in AGENT_IDS}
