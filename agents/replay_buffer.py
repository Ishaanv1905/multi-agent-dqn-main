from __future__ import annotations

from collections import deque
from dataclasses import dataclass
import random
from typing import Deque, Iterable

import numpy as np


@dataclass(frozen=True)
class Transition:
    state: np.ndarray
    action: int
    reward: float
    next_state: np.ndarray
    done: bool


class ReplayBuffer:
    def __init__(self, capacity: int = 20_000) -> None:
        self.capacity = capacity
        self._items: Deque[Transition] = deque(maxlen=capacity)

    def push(self, transition: Transition) -> None:
        self._items.append(transition)

    def sample(self, batch_size: int) -> list[Transition]:
        return random.sample(self._items, min(batch_size, len(self._items)))

    def __len__(self) -> int:
        return len(self._items)

    def extend(self, transitions: Iterable[Transition]) -> None:
        for transition in transitions:
            self.push(transition)

