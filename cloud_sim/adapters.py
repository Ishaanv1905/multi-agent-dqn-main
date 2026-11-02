from __future__ import annotations

from dataclasses import dataclass


@dataclass
class ScaleDecision:
    platform: str
    service: str
    replicas: int
    command: str
    dry_run: bool = True


class KubernetesSimulationAdapter:
    def __init__(self, deployment: str = "autoscaling-demo", namespace: str = "default", dry_run: bool = True) -> None:
        self.deployment = deployment
        self.namespace = namespace
        self.dry_run = dry_run

    def build_scale_decision(self, replicas: int) -> ScaleDecision:
        command = f"kubectl scale deployment/{self.deployment} --replicas={replicas} -n {self.namespace}"
        return ScaleDecision("kubernetes", self.deployment, replicas, command, self.dry_run)


class AwsEcsSimulationAdapter:
    def __init__(self, cluster: str = "autoscaling-demo", service: str = "node-service", dry_run: bool = True) -> None:
        self.cluster = cluster
        self.service = service
        self.dry_run = dry_run

    def build_scale_decision(self, replicas: int) -> ScaleDecision:
        command = (
            "aws ecs update-service "
            f"--cluster {self.cluster} --service {self.service} --desired-count {replicas}"
        )
        return ScaleDecision("aws-ecs", self.service, replicas, command, self.dry_run)

