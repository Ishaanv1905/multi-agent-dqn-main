from __future__ import annotations

import csv
import json
import math
import random
import subprocess
import time
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Iterable
from urllib.request import urlopen

from config import APP_BASE_URL, APP_CONTAINER_NAME, METRIC_SAMPLE_SECONDS, WORKLOAD_CSV, WORKLOAD_ROWS
from prediction import LSTMWorkloadPredictor


class MetricsProvider(ABC):
    @abstractmethod
    def reset(self) -> None:
        raise NotImplementedError

    @abstractmethod
    def sample(self) -> dict[str, float]:
        raise NotImplementedError


class HistoricalWorkloadProvider(MetricsProvider):
    def __init__(self, csv_path: Path = WORKLOAD_CSV, use_predictor: bool = True) -> None:
        self.csv_path = csv_path
        self.rows = self._load_or_generate(csv_path)
        self.index = 0
        self.predictor = LSTMWorkloadPredictor.from_rows(self.rows) if use_predictor else None
        self.history: list[float] = []

    def reset(self) -> None:
        self.index = random.randrange(0, max(1, len(self.rows) - 300))
        start = max(0, self.index - 24)
        self.history = [self.rows[i]["request_rate"] for i in range(start, self.index)]

    def sample(self) -> dict[str, float]:
        row = self.rows[self.index % len(self.rows)]
        self.index += 1
        metrics = dict(row)
        self.history.append(metrics["request_rate"])
        if len(self.history) > 48:
            self.history = self.history[-48:]
        metrics["predicted_request_rate"] = self._predict_request_rate(metrics)
        return metrics

    def _predict_request_rate(self, metrics: dict[str, float]) -> float:
        if self.predictor is None:
            return metrics["request_rate"]
        return self.predictor.predict_next(self.history)

    def _load_or_generate(self, path: Path) -> list[dict[str, float]]:
        if path.exists():
            with path.open("r", newline="", encoding="utf-8") as handle:
                reader = csv.DictReader(handle)
                return [{key: float(value) for key, value in row.items()} for row in reader]

        path.parent.mkdir(parents=True, exist_ok=True)
        rows = list(generate_workload_rows(WORKLOAD_ROWS))
        with path.open("w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=list(rows[0].keys()))
            writer.writeheader()
            writer.writerows(rows)
        return rows


class DockerStatsCollector:
    def __init__(self, container_name: str = APP_CONTAINER_NAME) -> None:
        self.container_name = container_name

    def sample(self) -> dict[str, float] | None:
        try:
            raw = subprocess.check_output(
                [
                    "docker",
                    "stats",
                    self.container_name,
                    "--no-stream",
                    "--format",
                    "{{json .}}",
                ],
                text=True,
                timeout=4,
            ).strip()
            if not raw:
                return None
            payload = json.loads(raw)
            return {
                "cpu_util": _percent(payload.get("CPUPerc", "0%")),
                "memory_util": _percent(payload.get("MemPerc", "0%")),
                "network_util": _network_percent(payload.get("NetIO", "0B / 0B")),
            }
        except Exception:
            return None


class AppMetricsClient:
    def __init__(self, base_url: str = APP_BASE_URL) -> None:
        self.base_url = base_url.rstrip("/")

    def sample(self) -> dict[str, float] | None:
        try:
            with urlopen(f"{self.base_url}/metrics", timeout=2) as response:
                payload = json.loads(response.read().decode("utf-8"))
            return {
                "request_rate": float(payload.get("requestRate", 0.0)),
                "queue_size": float(payload.get("queueDepth", 0.0)),
                "latency_ms": float(payload.get("avgLatencyMs", 0.0)),
            }
        except Exception:
            return None


class HybridMetricsProvider(MetricsProvider):
    def __init__(
        self,
        historical: HistoricalWorkloadProvider | None = None,
        live: bool = True,
        strict_live: bool = False,
    ) -> None:
        self.historical = historical or HistoricalWorkloadProvider()
        self.live = live
        self.strict_live = strict_live
        self.docker = DockerStatsCollector()
        self.app = AppMetricsClient()
        self.live_request_history: list[float] = []

    def reset(self) -> None:
        self.historical.reset()

    def sample(self) -> dict[str, float]:
        if not self.live:
            if self.strict_live:
                raise RuntimeError("strict_live=True requires live=True and running Docker/app metrics.")
            return self.historical.sample()

        docker_metrics = self.docker.sample()
        app_metrics = self.app.sample()
        if self.strict_live:
            if not docker_metrics or not app_metrics:
                raise RuntimeError(
                    "Strict live metrics are unavailable. Start Docker with "
                    "`docker compose up --build` and confirm http://localhost:3000/metrics responds."
                )
            metrics = {
                **docker_metrics,
                **app_metrics,
                "replica_count": 2.0,
            }
            metrics["predicted_request_rate"] = self._predict_live_request_rate(metrics["request_rate"])
            time.sleep(METRIC_SAMPLE_SECONDS)
            return metrics

        baseline = self.historical.sample()
        if docker_metrics:
            baseline.update(docker_metrics)
        if app_metrics:
            baseline.update(app_metrics)
            baseline["predicted_request_rate"] = self._predict_live_request_rate(baseline["request_rate"])
        time.sleep(METRIC_SAMPLE_SECONDS)
        return baseline

    def _predict_live_request_rate(self, request_rate: float) -> float:
        self.live_request_history.append(float(request_rate))
        if len(self.live_request_history) > 12:
            self.live_request_history = self.live_request_history[-12:]
        if len(self.live_request_history) < 3:
            return float(request_rate)
        recent = self.live_request_history[-3:]
        trend = recent[-1] - recent[0]
        return max(1.0, recent[-1] + trend * 0.5)


def generate_workload_rows(count: int) -> Iterable[dict[str, float]]:
    rng = random.Random(42)
    for i in range(count):
        daily = 0.5 + 0.5 * math.sin(i / 180.0)
        periodic = 0.5 + 0.5 * math.sin(i / 31.0)
        burst = rng.uniform(120, 420) if i % 900 in range(80, 145) else 0
        request_rate = max(20.0, 90 + daily * 180 + periodic * 80 + burst + rng.gauss(0, 18))
        cpu = min(100.0, 20 + request_rate / 7.0 + rng.gauss(0, 5))
        memory = min(100.0, 30 + request_rate / 12.0 + rng.gauss(0, 4))
        network = min(100.0, 15 + request_rate / 10.0 + rng.gauss(0, 6))
        queue = max(0.0, (request_rate - 240.0) / 5.0 + rng.gauss(0, 8))
        latency = max(35.0, 70 + queue * 2.5 + request_rate / 5.5 + rng.gauss(0, 15))
        yield {
            "cpu_util": round(cpu, 3),
            "memory_util": round(memory, 3),
            "network_util": round(network, 3),
            "request_rate": round(request_rate, 3),
            "queue_size": round(queue, 3),
            "latency_ms": round(latency, 3),
            "replica_count": 2.0,
        }


def _percent(value: str) -> float:
    return float(value.replace("%", "").strip() or 0.0)


def _network_percent(value: str) -> float:
    parts = value.split("/")
    total_mb = 0.0
    for part in parts:
        part = part.strip().upper()
        number = "".join(ch for ch in part if ch.isdigit() or ch == ".")
        if not number:
            continue
        multiplier = 1.0
        if "GB" in part:
            multiplier = 1024.0
        elif "KB" in part:
            multiplier = 1.0 / 1024.0
        total_mb += float(number) * multiplier
    return min(100.0, total_mb / 8.0)
