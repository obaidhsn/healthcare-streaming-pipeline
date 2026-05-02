import subprocess
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent

cmd = [
    sys.executable,
    "-m",
    "kafka_layer.kafka_consumer_to_mongo",
]

print("Starting Kafka Consumer (writes to MongoDB)")
print(f"Command: {' '.join(cmd)}")
subprocess.run(cmd, cwd=PROJECT_ROOT)
