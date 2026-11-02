from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from agents import IndependentDQNAutoscaler
from baseline import ThresholdAutoscalerPolicy
from cloud_sim import AwsEcsSimulationAdapter, KubernetesSimulationAdapter
from environment import AutoscalingEnvironment
from metrics import HybridMetricsProvider


def test_environment_and_agents_step() -> None:
    env = AutoscalingEnvironment(HybridMetricsProvider(live=False), max_steps=3)
    agents = IndependentDQNAutoscaler(state_dim=env.state_dim)
    obs = env.reset()
    actions = agents.act(obs)
    result = env.step(actions)
    assert set(result.observations) == {"cpu", "memory", "network", "scheduler"}
    assert set(result.rewards) == {"cpu", "memory", "network", "scheduler"}
    assert "latency_ms" in result.info
    assert "predicted_request_rate" in result.info


def test_extended_scope_helpers() -> None:
    env = AutoscalingEnvironment(HybridMetricsProvider(live=False), max_steps=2)
    obs = env.reset()
    policy = ThresholdAutoscalerPolicy()
    actions = policy.act(obs)
    assert actions["scheduler"] in {0, 1, 2}
    assert "kubectl scale" in KubernetesSimulationAdapter().build_scale_decision(3).command
    assert "aws ecs update-service" in AwsEcsSimulationAdapter().build_scale_decision(3).command


if __name__ == "__main__":
    test_environment_and_agents_step()
    test_extended_scope_helpers()
    print("smoke test passed")
