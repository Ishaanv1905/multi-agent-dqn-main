from __future__ import annotations

import random
from pathlib import Path

import numpy as np

from agents.q_network import QNetwork
from agents.replay_buffer import ReplayBuffer, Transition


class DQNAgent:
    def __init__(
        self,
        agent_id: str,
        state_dim: int,
        action_dim: int = 3,
        learning_rate: float = 0.0015,
        gamma: float = 0.95,
        epsilon: float = 1.0,
        epsilon_min: float = 0.05,
        epsilon_decay: float = 0.985,
        seed: int = 7,
    ) -> None:
        self.agent_id = agent_id
        self.state_dim = state_dim
        self.action_dim = action_dim
        self.learning_rate = learning_rate
        self.gamma = gamma
        self.epsilon = epsilon
        self.epsilon_min = epsilon_min
        self.epsilon_decay = epsilon_decay
        self.online = QNetwork(state_dim, action_dim, seed=seed)
        self.target = QNetwork(state_dim, action_dim, seed=seed + 101)
        self.target.copy_from(self.online)
        self.replay = ReplayBuffer()
        self.learn_steps = 0

    def act(self, state: np.ndarray, training: bool = True) -> int:
        if training and random.random() < self.epsilon:
            return random.randrange(self.action_dim)
        return int(np.argmax(self.online.predict(state)[0]))

    def remember(self, state: np.ndarray, action: int, reward: float, next_state: np.ndarray, done: bool) -> None:
        self.replay.push(Transition(state, action, reward, next_state, done))

    def learn(self, batch_size: int, target_sync_interval: int) -> float | None:
        if len(self.replay) < batch_size:
            return None
        batch = self.replay.sample(batch_size)
        states = np.vstack([item.state for item in batch])
        next_states = np.vstack([item.next_state for item in batch])
        current_q = self.online.predict(states)
        next_q = self.target.predict(next_states)

        target_q = current_q.copy()
        for i, item in enumerate(batch):
            bootstrap = 0.0 if item.done else self.gamma * float(np.max(next_q[i]))
            target_q[i, item.action] = item.reward + bootstrap

        loss = self.online.train_step(states, target_q, self.learning_rate)
        self.learn_steps += 1
        if self.learn_steps % target_sync_interval == 0:
            self.target.copy_from(self.online)
        self.epsilon = max(self.epsilon_min, self.epsilon * self.epsilon_decay)
        return loss

    def save(self, directory: Path) -> None:
        directory.mkdir(parents=True, exist_ok=True)
        np.savez(
            directory / f"{self.agent_id}_dqn.npz",
            **self.online.state_dict(),
            epsilon=np.array([self.epsilon]),
        )

    def load(self, path: Path) -> None:
        payload = np.load(path)
        self.online.load_state_dict({key: payload[key] for key in ("w1", "b1", "w2", "b2")})
        self.target.copy_from(self.online)
        self.epsilon = float(payload.get("epsilon", np.array([self.epsilon]))[0])

