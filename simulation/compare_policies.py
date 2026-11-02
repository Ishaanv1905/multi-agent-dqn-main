from __future__ import annotations

import argparse
import csv
from datetime import datetime
from pathlib import Path
import sys
from statistics import mean

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from agents import IndependentDQNAutoscaler
from baseline import ThresholdAutoscalerPolicy
from config import LATENCY_SLA_MS, MODELS_DIR, RESULTS_DIR
from environment import AutoscalingEnvironment
from metrics import HybridMetricsProvider
from visualization.plots import write_comparison_artifacts, write_run_artifacts


def run_policy(policy: object, steps: int, live: bool, strict_live: bool = False) -> list[dict[str, float]]:
    env = AutoscalingEnvironment(HybridMetricsProvider(live=live, strict_live=strict_live), max_steps=steps)
    obs = env.reset()
    rows = []
    for step in range(steps):
        actions = policy.act(obs, training=False)
        result = env.step(actions)
        reward = sum(result.rewards.values()) / len(result.rewards)
        rows.append({"episode": 1, "step": step, "reward": reward, **result.info})
        obs = result.observations
        if result.done:
            break
    return rows


def compare(model_run: str, steps: int, live: bool, strict_live: bool = False) -> Path:
    run_dir = RESULTS_DIR / f"comparison_{datetime.now().strftime('%Y_%m_%d_%H%M%S')}"
    run_dir.mkdir(parents=True, exist_ok=True)

    probe_env = AutoscalingEnvironment(HybridMetricsProvider(live=False), max_steps=1)
    rl_policy = IndependentDQNAutoscaler(state_dim=probe_env.state_dim, epsilon=0.0)
    rl_policy.load(MODELS_DIR / model_run)
    threshold_policy = ThresholdAutoscalerPolicy()

    rl_rows = run_policy(rl_policy, steps, live, strict_live)
    threshold_rows = run_policy(threshold_policy, steps, live, strict_live)

    write_policy_rows(run_dir / "rl_metrics.csv", rl_rows)
    write_policy_rows(run_dir / "threshold_metrics.csv", threshold_rows)
    write_run_artifacts(run_dir / "rl", rl_rows)
    write_run_artifacts(run_dir / "threshold", threshold_rows)
    summary = {
        "rl_avg_reward": mean(row["reward"] for row in rl_rows),
        "threshold_avg_reward": mean(row["reward"] for row in threshold_rows),
        "rl_avg_latency_ms": mean(row["latency_ms"] for row in rl_rows),
        "threshold_avg_latency_ms": mean(row["latency_ms"] for row in threshold_rows),
        "rl_sla_violation_rate": mean(1.0 if row["latency_ms"] > LATENCY_SLA_MS else 0.0 for row in rl_rows),
        "threshold_sla_violation_rate": mean(1.0 if row["latency_ms"] > LATENCY_SLA_MS else 0.0 for row in threshold_rows),
        "rl_avg_replicas": mean(row["replica_count"] for row in rl_rows),
        "threshold_avg_replicas": mean(row["replica_count"] for row in threshold_rows),
    }
    write_comparison_csv(run_dir / "comparison_summary.csv", summary)
    write_comparison_artifacts(run_dir, summary)
    return run_dir


def write_policy_rows(path: Path, rows: list[dict[str, float]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)


def write_comparison_csv(path: Path, summary: dict[str, float]) -> None:
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=["metric", "value"])
        writer.writeheader()
        for metric, value in summary.items():
            writer.writerow({"metric": metric, "value": f"{value:.4f}"})


def main() -> None:
    parser = argparse.ArgumentParser(description="Compare Independent DQN against threshold-based autoscaling.")
    parser.add_argument("model_run", help="Model folder under models/")
    parser.add_argument("--steps", type=int, default=240)
    parser.add_argument("--live", action="store_true")
    parser.add_argument("--strict-live", action="store_true")
    args = parser.parse_args()
    print(compare(args.model_run, args.steps, args.live, args.strict_live))


if __name__ == "__main__":
    main()
