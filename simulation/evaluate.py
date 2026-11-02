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
from config import MODELS_DIR, RESULTS_DIR
from environment import AutoscalingEnvironment
from metrics import HybridMetricsProvider
from visualization.plots import write_run_artifacts


def evaluate(model_run: str, steps: int, live: bool, strict_live: bool = False) -> Path:
    provider = HybridMetricsProvider(live=live, strict_live=strict_live)
    env = AutoscalingEnvironment(provider, max_steps=steps)
    autoscaler = IndependentDQNAutoscaler(state_dim=env.state_dim, epsilon=0.0)
    autoscaler.load(MODELS_DIR / model_run)
    run_dir = RESULTS_DIR / f"eval_{datetime.now().strftime('%Y_%m_%d_%H%M%S')}"
    run_dir.mkdir(parents=True, exist_ok=True)

    rows = []
    obs = env.reset()
    for step in range(steps):
        actions = autoscaler.act(obs, training=False)
        result = env.step(actions)
        reward = sum(result.rewards.values()) / len(result.rewards)
        rows.append({"episode": 1, "step": step, "reward": reward, **result.info})
        obs = result.observations
        if result.done:
            break

    with (run_dir / "metrics.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)
    write_run_artifacts(run_dir, rows)
    return run_dir


def main() -> None:
    parser = argparse.ArgumentParser(description="Evaluate trained Independent DQN autoscaling agents.")
    parser.add_argument("model_run", help="Model folder under models/, for example run_2026_05_10_1030")
    parser.add_argument("--steps", type=int, default=240)
    parser.add_argument("--live", action="store_true")
    parser.add_argument("--strict-live", action="store_true")
    args = parser.parse_args()
    print(evaluate(args.model_run, args.steps, args.live, args.strict_live))


if __name__ == "__main__":
    main()
