from __future__ import annotations

import argparse
import csv
from datetime import datetime
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from agents import IndependentDQNAutoscaler
from config import (
    BATCH_SIZE,
    CHECKPOINT_INTERVAL,
    EPSILON_DECAY,
    EPSILON_END,
    EPSILON_START,
    GAMMA,
    LEARNING_RATE,
    MODELS_DIR,
    RESULTS_DIR,
    STEPS_PER_EPISODE,
    TARGET_SYNC_INTERVAL,
    TRAINING_EPISODES,
)
from environment import AutoscalingEnvironment
from metrics import HybridMetricsProvider
from visualization.plots import write_run_artifacts


def train(episodes: int, steps: int, live: bool, strict_live: bool = False) -> Path:
    run_dir = RESULTS_DIR / f"run_{datetime.now().strftime('%Y_%m_%d_%H%M%S')}"
    run_dir.mkdir(parents=True, exist_ok=True)
    model_dir = MODELS_DIR / run_dir.name
    provider = HybridMetricsProvider(live=live, strict_live=strict_live)
    env = AutoscalingEnvironment(provider, max_steps=steps)
    autoscaler = IndependentDQNAutoscaler(
        state_dim=env.state_dim,
        learning_rate=LEARNING_RATE,
        gamma=GAMMA,
        epsilon=EPSILON_START,
        epsilon_min=EPSILON_END,
        epsilon_decay=EPSILON_DECAY,
    )

    trace: list[dict[str, float]] = []
    for episode in range(1, episodes + 1):
        obs = env.reset()
        episode_reward = 0.0
        for step in range(steps):
            actions = autoscaler.act(obs, training=True)
            result = env.step(actions)
            autoscaler.remember(obs, actions, result.rewards, result.observations, result.done)
            autoscaler.learn(BATCH_SIZE, TARGET_SYNC_INTERVAL)
            obs = result.observations
            reward = sum(result.rewards.values()) / len(result.rewards)
            episode_reward += reward
            trace.append(
                {
                    "episode": episode,
                    "step": step,
                    "reward": reward,
                    "episode_reward": episode_reward,
                    **result.info,
                }
            )
            if result.done:
                break
        print(f"episode={episode:03d} reward={episode_reward:8.2f} epsilon={autoscaler.agents['cpu'].epsilon:.3f}")
        if episode % CHECKPOINT_INTERVAL == 0:
            autoscaler.save(model_dir)

    autoscaler.save(model_dir)
    write_metrics_csv(run_dir / "metrics.csv", trace)
    write_run_artifacts(run_dir, trace)
    return run_dir


def write_metrics_csv(path: Path, rows: list[dict[str, float]]) -> None:
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)


def main() -> None:
    parser = argparse.ArgumentParser(description="Train Independent DQN agents for cloud autoscaling.")
    parser.add_argument("--episodes", type=int, default=TRAINING_EPISODES)
    parser.add_argument("--steps", type=int, default=STEPS_PER_EPISODE)
    parser.add_argument("--live", action="store_true", help="Use Docker/app metrics when available.")
    parser.add_argument("--strict-live", action="store_true", help="Require live Docker/app metrics and disable dataset fallback.")
    args = parser.parse_args()
    run_dir = train(args.episodes, args.steps, args.live, args.strict_live)
    print(f"saved run artifacts to {run_dir}")


if __name__ == "__main__":
    main()
