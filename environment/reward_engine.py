from __future__ import annotations

from config import (
    LATENCY_SLA_MS,
    QUEUE_SLA,
    TARGET_CPU_HIGH,
    TARGET_CPU_LOW,
    TARGET_MEMORY_HIGH,
    TARGET_NETWORK_HIGH,
)


def shared_reward(previous: dict[str, float], current: dict[str, float], replica_delta: int) -> float:
    reward = 0.0
    latency_change = previous["latency_ms"] - current["latency_ms"]
    queue_change = previous["queue_size"] - current["queue_size"]

    reward += 0.035 * latency_change
    reward += 0.04 * queue_change

    if current["latency_ms"] <= LATENCY_SLA_MS:
        reward += 2.0
    else:
        reward -= 5.0 + (current["latency_ms"] - LATENCY_SLA_MS) / 60.0

    if current["queue_size"] <= QUEUE_SLA:
        reward += 1.0
    else:
        reward -= 3.0 + (current["queue_size"] - QUEUE_SLA) / 30.0

    efficient_cpu = TARGET_CPU_LOW <= current["cpu_util"] <= TARGET_CPU_HIGH
    efficient_memory = current["memory_util"] <= TARGET_MEMORY_HIGH
    efficient_network = current["network_util"] <= TARGET_NETWORK_HIGH
    if efficient_cpu and efficient_memory and efficient_network:
        reward += 2.5

    idle_waste = current["replica_count"] > 1 and current["cpu_util"] < TARGET_CPU_LOW and current["request_rate"] < 120
    if idle_waste:
        reward -= 1.3 * (current["replica_count"] - 1)

    if replica_delta > 0 and current["latency_ms"] < previous["latency_ms"] and current["queue_size"] <= previous["queue_size"]:
        reward += 1.5
    if replica_delta < 0 and current["latency_ms"] > LATENCY_SLA_MS:
        reward -= 4.0

    return float(max(-20.0, min(12.0, reward)))


def agent_rewards(shared: float, actions: dict[str, int], current: dict[str, float]) -> dict[str, float]:
    rewards = {agent_id: shared for agent_id in actions}
    pressure = {
        "cpu": current["cpu_util"],
        "memory": current["memory_util"],
        "network": current["network_util"],
        "scheduler": max(current["latency_ms"] / LATENCY_SLA_MS * 70.0, current["queue_size"]),
    }
    for agent_id, action in actions.items():
        if action == 2 and pressure[agent_id] > 75.0:
            rewards[agent_id] += 1.0
        if action == 0 and pressure[agent_id] < 35.0:
            rewards[agent_id] += 0.8
        if action == 2 and pressure[agent_id] < 35.0:
            rewards[agent_id] -= 1.0
        if action == 0 and pressure[agent_id] > 80.0:
            rewards[agent_id] -= 1.4
    return rewards

