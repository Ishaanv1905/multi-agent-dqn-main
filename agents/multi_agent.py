from __future__ import annotations

from pathlib import Path

import numpy as np

from agents.dqn_agent import DQNAgent
from config import AGENT_IDS


class IndependentDQNAutoscaler:
    def __init__(self, state_dim: int, **agent_kwargs: object) -> None:
        self.agents = {
            agent_id: DQNAgent(agent_id=agent_id, state_dim=state_dim, seed=31 + i * 17, **agent_kwargs)
            for i, agent_id in enumerate(AGENT_IDS)
        }

    def act(self, observations: dict[str, np.ndarray], training: bool = True) -> dict[str, int]:
        return {
            agent_id: agent.act(observations[agent_id], training=training)
            for agent_id, agent in self.agents.items()
        }

    def remember(
        self,
        observations: dict[str, np.ndarray],
        actions: dict[str, int],
        rewards: dict[str, float],
        next_observations: dict[str, np.ndarray],
        done: bool,
    ) -> None:
        for agent_id, agent in self.agents.items():
            agent.remember(
                observations[agent_id],
                actions[agent_id],
                rewards[agent_id],
                next_observations[agent_id],
                done,
            )

    def learn(self, batch_size: int, target_sync_interval: int) -> dict[str, float]:
        losses: dict[str, float] = {}
        for agent_id, agent in self.agents.items():
            loss = agent.learn(batch_size, target_sync_interval)
            if loss is not None:
                losses[agent_id] = loss
        return losses

    def save(self, directory: Path) -> None:
        for agent in self.agents.values():
            agent.save(directory)

    def load(self, directory: Path) -> None:
        for agent_id, agent in self.agents.items():
            path = directory / f"{agent_id}_dqn.npz"
            if path.exists():
                agent.load(path)

