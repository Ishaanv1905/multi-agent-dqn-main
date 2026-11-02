from __future__ import annotations

from dataclasses import dataclass

import numpy as np


@dataclass
class NetworkWeights:
    w1: np.ndarray
    b1: np.ndarray
    w2: np.ndarray
    b2: np.ndarray


class QNetwork:
    """Small NumPy MLP used as the DQN function approximator."""

    def __init__(self, input_dim: int, output_dim: int, hidden_dim: int = 64, seed: int = 7) -> None:
        rng = np.random.default_rng(seed)
        self.weights = NetworkWeights(
            w1=rng.normal(0, 0.12, size=(input_dim, hidden_dim)).astype(np.float64),
            b1=np.zeros(hidden_dim, dtype=np.float64),
            w2=rng.normal(0, 0.12, size=(hidden_dim, output_dim)).astype(np.float64),
            b2=np.zeros(output_dim, dtype=np.float64),
        )

    def predict(self, states: np.ndarray) -> np.ndarray:
        states = np.atleast_2d(states).astype(np.float64)
        hidden = np.maximum(0.0, states @ self.weights.w1 + self.weights.b1)
        return hidden @ self.weights.w2 + self.weights.b2

    def train_step(self, states: np.ndarray, target_q: np.ndarray, learning_rate: float) -> float:
        states = np.atleast_2d(states).astype(np.float64)
        hidden_pre = states @ self.weights.w1 + self.weights.b1
        hidden = np.maximum(0.0, hidden_pre)
        pred = hidden @ self.weights.w2 + self.weights.b2
        error = pred - target_q
        loss = float(np.mean(error * error))

        batch_scale = 2.0 / states.shape[0]
        grad_out = error * batch_scale
        grad_w2 = hidden.T @ grad_out
        grad_b2 = grad_out.sum(axis=0)
        grad_hidden = grad_out @ self.weights.w2.T
        grad_hidden[hidden_pre <= 0] = 0.0
        grad_w1 = states.T @ grad_hidden
        grad_b1 = grad_hidden.sum(axis=0)

        for grad in (grad_w1, grad_b1, grad_w2, grad_b2):
            np.clip(grad, -5.0, 5.0, out=grad)

        self.weights.w1 -= learning_rate * grad_w1
        self.weights.b1 -= learning_rate * grad_b1
        self.weights.w2 -= learning_rate * grad_w2
        self.weights.b2 -= learning_rate * grad_b2
        return loss

    def copy_from(self, other: "QNetwork") -> None:
        self.weights = NetworkWeights(
            w1=other.weights.w1.copy(),
            b1=other.weights.b1.copy(),
            w2=other.weights.w2.copy(),
            b2=other.weights.b2.copy(),
        )

    def state_dict(self) -> dict[str, np.ndarray]:
        return {
            "w1": self.weights.w1,
            "b1": self.weights.b1,
            "w2": self.weights.w2,
            "b2": self.weights.b2,
        }

    def load_state_dict(self, state: dict[str, np.ndarray]) -> None:
        self.weights = NetworkWeights(
            w1=state["w1"],
            b1=state["b1"],
            w2=state["w2"],
            b2=state["b2"],
        )

