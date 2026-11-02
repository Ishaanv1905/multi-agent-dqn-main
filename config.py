from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent
DATA_DIR = ROOT_DIR / "data"
RESULTS_DIR = ROOT_DIR / "results"
MODELS_DIR = ROOT_DIR / "models"

WORKLOAD_CSV = DATA_DIR / "borg_like_cloud_workload_100000.csv"
WORKLOAD_ROWS = 100_000

AGENT_IDS = ("cpu", "memory", "network", "scheduler")
STATE_FEATURES = (
    "cpu_util",
    "memory_util",
    "network_util",
    "request_rate",
    "queue_size",
    "latency_ms",
    "replica_count",
    "predicted_request_rate",
)

ACTION_DECREASE = 0
ACTION_MAINTAIN = 1
ACTION_INCREASE = 2
ACTION_NAMES = {
    ACTION_DECREASE: "decrease",
    ACTION_MAINTAIN: "maintain",
    ACTION_INCREASE: "increase",
}

MIN_REPLICAS = 1
MAX_REPLICAS = 8
DEFAULT_REPLICAS = 2

LATENCY_SLA_MS = 250.0
QUEUE_SLA = 80.0
TARGET_CPU_LOW = 35.0
TARGET_CPU_HIGH = 75.0
TARGET_MEMORY_HIGH = 80.0
TARGET_NETWORK_HIGH = 80.0

TRAINING_EPISODES = 60
STEPS_PER_EPISODE = 360
BATCH_SIZE = 64
GAMMA = 0.97
LEARNING_RATE = 0.0012
EPSILON_START = 1.0
EPSILON_END = 0.05
EPSILON_DECAY = 0.992
TARGET_SYNC_INTERVAL = 40
CHECKPOINT_INTERVAL = 10

LSTM_SEQUENCE_LENGTH = 12
LSTM_HIDDEN_DIM = 24
LSTM_TRAINING_ROWS = 8_000

METRIC_SAMPLE_SECONDS = 1.0
APP_BASE_URL = "http://localhost:3000"
APP_CONTAINER_NAME = "dqn-node-app"
