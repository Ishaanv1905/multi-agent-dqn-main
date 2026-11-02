from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from config import LSTM_HIDDEN_DIM, LSTM_SEQUENCE_LENGTH, LSTM_TRAINING_ROWS


@dataclass
class PredictorStats:
    mean: float
    std: float


class LSTMWorkloadPredictor:
    """Lightweight deep recurrent workload forecaster.

    The LSTM gates are fixed random features and the output head is fitted with
    ridge regression. That keeps the project dependency-light while still using
    a real gated recurrent representation instead of a linear trend model.
    """

    def __init__(self, sequence_length: int = LSTM_SEQUENCE_LENGTH, hidden_dim: int = LSTM_HIDDEN_DIM) -> None:
        self.sequence_length = sequence_length
        self.hidden_dim = hidden_dim
        rng = np.random.default_rng(123)
        input_dim = 1
        gate_dim = input_dim + hidden_dim
        self.w_i = rng.normal(0, 0.35, size=(gate_dim, hidden_dim))
        self.w_f = rng.normal(0, 0.35, size=(gate_dim, hidden_dim))
        self.w_o = rng.normal(0, 0.35, size=(gate_dim, hidden_dim))
        self.w_g = rng.normal(0, 0.35, size=(gate_dim, hidden_dim))
        self.b_i = np.zeros(hidden_dim)
        self.b_f = np.ones(hidden_dim) * 0.8
        self.b_o = np.zeros(hidden_dim)
        self.b_g = np.zeros(hidden_dim)
        self.head = np.zeros(hidden_dim + 1)
        self.stats = PredictorStats(mean=0.0, std=1.0)

    @classmethod
    def from_rows(cls, rows: list[dict[str, float]]) -> "LSTMWorkloadPredictor":
        predictor = cls()
        rates = np.array([row["request_rate"] for row in rows[:LSTM_TRAINING_ROWS]], dtype=np.float64)
        predictor.fit(rates)
        return predictor

    def fit(self, request_rates: np.ndarray) -> None:
        self.stats = PredictorStats(mean=float(request_rates.mean()), std=float(request_rates.std() + 1e-6))
        normalized = (request_rates - self.stats.mean) / self.stats.std
        if len(normalized) <= self.sequence_length + 1:
            return

        features = []
        targets = []
        limit = len(normalized) - self.sequence_length - 1
        for start in range(limit):
            seq = normalized[start : start + self.sequence_length]
            features.append(self._encode(seq))
            targets.append(normalized[start + self.sequence_length])

        x = np.vstack(features)
        y = np.array(targets)
        x_aug = np.c_[x, np.ones(len(x))]
        ridge = 0.08 * np.eye(x_aug.shape[1])
        self.head = np.linalg.solve(x_aug.T @ x_aug + ridge, x_aug.T @ y)

    def predict_next(self, history: list[float]) -> float:
        if not history:
            return self.stats.mean
        values = history[-self.sequence_length :]
        if len(values) < self.sequence_length:
            values = [values[0]] * (self.sequence_length - len(values)) + values
        seq = (np.array(values, dtype=np.float64) - self.stats.mean) / self.stats.std
        encoded = self._encode(seq)
        pred_norm = float(np.r_[encoded, 1.0] @ self.head)
        return max(1.0, pred_norm * self.stats.std + self.stats.mean)

    def _encode(self, sequence: np.ndarray) -> np.ndarray:
        h = np.zeros(self.hidden_dim)
        c = np.zeros(self.hidden_dim)
        for value in sequence:
            xh = np.r_[np.array([value]), h]
            i = _sigmoid(xh @ self.w_i + self.b_i)
            f = _sigmoid(xh @ self.w_f + self.b_f)
            o = _sigmoid(xh @ self.w_o + self.b_o)
            g = np.tanh(xh @ self.w_g + self.b_g)
            c = f * c + i * g
            h = o * np.tanh(c)
        return h


def _sigmoid(value: np.ndarray) -> np.ndarray:
    return 1.0 / (1.0 + np.exp(-np.clip(value, -40.0, 40.0)))

