# Multi-Agent Independent DQN for Cloud Autoscaling

This project implements a demo-ready reinforcement learning autoscaler using four independent DQN agents:

- CPU agent
- Memory agent
- Network agent
- Scheduler agent

The Python side trains, evaluates, and compares the agents against a threshold-based autoscaler. The Docker side runs a live Node.js service and a k6 traffic generator so the environment can use real request latency, request rate, queue depth, and Docker resource metrics when Docker is available.

There are two execution modes:

- Offline dataset mode: uses `data/borg_like_cloud_workload_100000.csv` for repeatable training and testing.
- Strict live Docker mode: uses only Docker/app metrics and fails immediately if live metrics are unavailable.

For a client demo where fallback data should not be used, run with both `--live` and `--strict-live`.

## Project Layout

```text
data/              workload history
docker/            Node service, Dockerfile, Docker Compose, k6 load script
environment/       multi-agent autoscaling environment and reward engine
agents/            Independent DQN agents, replay buffer, NumPy Q-network
metrics/           Docker/app metrics plus historical fallback
prediction/        lightweight LSTM-style recurrent workload predictor
baseline/          threshold/rule-based autoscaler baseline
cloud_sim/         Kubernetes and AWS ECS scaling command simulators
training/          training entry point
simulation/        evaluation, comparison, and cloud scale demo entry points
visualization/     SVG charts and HTML dashboard
results/           timestamped run artifacts
models/            DQN checkpoints
tests/             smoke tests
```

## Quick Offline Demo

Use the bundled or local Python interpreter:

```bash
python training/train_dqn.py --episodes 3 --steps 80
```

What this command does:

- Starts DQN training.
- Runs 3 training episodes.
- Runs 80 environment steps per episode.
- Uses the 100,000-row workload CSV instead of Docker.
- Saves trained agent checkpoints under `models/run_*`.
- Saves charts and dashboard output under `results/run_*`.

This creates:

- `results/run_*/metrics.csv`
- reward, latency, queue, CPU, memory, replica, and traffic charts
- `results/run_*/dashboard.html`
- `models/run_*/*_dqn.npz`

For stronger final-demo graphs, run more iterations:

```bash
python training/train_dqn.py --episodes 60 --steps 360
```

What this command does:

- Runs a longer training session for final-demo-quality results.
- Gives the DQN agents more experience.
- Produces smoother reward, latency, queue, traffic, and replica charts.

## Live Docker Demo

Start the Node service and k6 load generator:

```bash
cd docker
docker compose up --build
```

What this command does:

- Moves into the Docker project folder.
- Builds the Node.js service image.
- Starts the Node.js app container.
- Starts the k6 load generator container.
- Generates changing real-time HTTP traffic against the app.

In another terminal:

```bash
python training/train_dqn.py --episodes 5 --steps 120 --live
```

What this command does:

- Trains the DQN agents while reading live Docker/app metrics when available.
- Uses Docker CPU, memory, and network stats.
- Uses the Node app `/metrics` endpoint for request rate, latency, and queue depth.
- Falls back to dataset values only for missing metrics.

For a no-fallback live demo:

```bash
python training/train_dqn.py --episodes 5 --steps 120 --live --strict-live
```

What this command does:

- Requires Docker and the Node app metrics endpoint to be running.
- Does not use dataset fallback values.
- Stops with an error if live metrics are unavailable.

The live run blends:

- Docker CPU/memory/network stats
- Node `/metrics` response timings and request rate
- historical workload fallback when a metric is missing

## Evaluation

After training, evaluate a saved model folder:

```bash
python simulation/evaluate.py run_YYYY_MM_DD_HHMMSS --steps 180
```

What this command does:

- Loads trained DQN model files from `models/run_YYYY_MM_DD_HHMMSS`.
- Runs the learned policy without exploration.
- Saves evaluation metrics, charts, and dashboard output.

Add `--live` to evaluate against the Dockerized service. Add `--strict-live` if dataset fallback must be disabled:

```bash
python simulation/evaluate.py run_YYYY_MM_DD_HHMMSS --steps 180 --live --strict-live
```

## RL vs Rule-Based Comparison

Run a trained DQN policy against the threshold baseline:

```bash
python simulation/compare_policies.py run_YYYY_MM_DD_HHMMSS --steps 240
```

What this command does:

- Loads the trained DQN agents.
- Runs the DQN autoscaler.
- Runs the threshold/rule-based autoscaler.
- Compares reward, latency, SLA violations, and replica usage.
- Saves a comparison dashboard.

This creates:

- `results/comparison_*/rl_metrics.csv`
- `results/comparison_*/threshold_metrics.csv`
- `results/comparison_*/comparison_summary.csv`
- `results/comparison_*/comparison_dashboard.html`

For strict live comparison:

```bash
python simulation/compare_policies.py run_YYYY_MM_DD_HHMMSS --steps 240 --live --strict-live
```

## Workload Prediction

The environment includes `predicted_request_rate` in the state vector. It is produced by `prediction/LSTMWorkloadPredictor`, a lightweight gated recurrent predictor trained from the first rows of the 100,000-row workload dataset. This gives the agents short-term demand context instead of relying only on current metrics.

## Kubernetes / AWS Simulation

The project includes dry-run cloud adapters:

```bash
python simulation/cloud_scale_demo.py --platform kubernetes --replicas 4
python simulation/cloud_scale_demo.py --platform aws-ecs --replicas 4
```

What these commands do:

- Show how a replica decision maps to cloud scaling commands.
- Kubernetes example prints a `kubectl scale deployment/...` command.
- AWS ECS example prints an `aws ecs update-service ... --desired-count` command.
- These are dry-run simulations and do not change real cloud infrastructure.

These commands do not change real infrastructure by default. They show how learned replica decisions map to `kubectl scale` or `aws ecs update-service`.

## Reward Design

The reward engine favors:

- low latency under the SLA threshold
- stable or shrinking queues
- efficient CPU, memory, and network utilization
- scaling up under pressure
- scaling down during idle periods

It penalizes:

- latency spikes
- queue growth
- over-scaling during low demand
- scaling down while the system is overloaded

## Notes

The DQN implementation is pure NumPy for portability and explainability. It still includes the standard DQN pieces: replay buffer, epsilon-greedy exploration, target network synchronization, checkpointing, and independent per-agent Q-functions.

## VS Code Terminal Walkthrough

Open this folder in VS Code:

```text
C:\Users\Sid Grey\Documents\New project
```

Open `Terminal > New Terminal`, then run commands from the project root.

If your `python` command is not configured, use the bundled Python path:

```powershell
python tests\test_smoke.py
```

What this command does:

- Runs the smoke test.
- Checks that the environment, DQN agents, threshold baseline, predictor feature, and cloud simulation helpers can load and execute.

Quick training:

```powershell
python training\train_dqn.py --episodes 3 --steps 80
```

Fuller training:

```powershell
python training\train_dqn.py --episodes 60 --steps 360
```

Find trained model folders:

```powershell
Get-ChildItem models
```

Evaluate a model:

```powershell
python simulation\evaluate.py run_YYYY_MM_DD_HHMMSS --steps 180
```

Compare DQN against the threshold baseline:

```powershell
python simulation\compare_policies.py run_YYYY_MM_DD_HHMMSS --steps 240
```

Start live Docker traffic in terminal 1:

```powershell
cd "C:\Users\Sid Grey\Documents\New project\docker"
docker compose up --build
```

Train using strict live metrics in terminal 2:

```powershell
cd "C:\Users\Sid Grey\Documents\New project"
python training\train_dqn.py --episodes 5 --steps 120 --live --strict-live
```

View generated analysis:

```powershell
Get-ChildItem results
```

Open the latest `dashboard.html` or `comparison_dashboard.html` in a browser.

## Data Authenticity Notes

The DQN model generates scaling decisions, not the raw workload itself. Raw metrics come from one of two sources:

- Offline mode: the 100,000-row workload CSV.
- Strict live mode: Docker stats plus the Node app `/metrics` endpoint.

For client-facing "no mock / no fallback" runs, use strict live mode:

```bash
python training/train_dqn.py --episodes 5 --steps 120 --live --strict-live
python simulation/compare_policies.py run_YYYY_MM_DD_HHMMSS --steps 240 --live --strict-live
```

In strict live mode, the project does not silently fall back to the CSV. If Docker or the app metrics endpoint is unavailable, the run fails so the demo cannot accidentally mix live and fallback data.
