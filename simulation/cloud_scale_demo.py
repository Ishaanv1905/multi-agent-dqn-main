from __future__ import annotations

import argparse
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from cloud_sim import AwsEcsSimulationAdapter, KubernetesSimulationAdapter


def main() -> None:
    parser = argparse.ArgumentParser(description="Show how RL replica decisions map to cloud scaling commands.")
    parser.add_argument("--replicas", type=int, default=3)
    parser.add_argument("--platform", choices=("kubernetes", "aws-ecs"), default="kubernetes")
    args = parser.parse_args()

    adapter = KubernetesSimulationAdapter() if args.platform == "kubernetes" else AwsEcsSimulationAdapter()
    decision = adapter.build_scale_decision(args.replicas)
    print(f"platform={decision.platform}")
    print(f"service={decision.service}")
    print(f"replicas={decision.replicas}")
    print(f"dry_run={decision.dry_run}")
    print(decision.command)


if __name__ == "__main__":
    main()

