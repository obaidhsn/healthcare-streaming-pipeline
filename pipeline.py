import subprocess
import sys
import threading
import time
import logging
from pathlib import Path
from typing import Optional, Tuple

from ingestion_from_mongo.fetch_mongo_data import MongoBatchReader
from orchestrarion.prefect_flows import generate_data_flow, process_batch_flow


PROJECT_ROOT = Path(__file__).resolve().parent

NUM_BATCHES_PER_CYCLE = 1
GENERATION_INTERVAL_SECONDS = 10
GENERATION_ERROR_WAIT_SECONDS = 30


# ----------------------------
# Logging setup
# ----------------------------
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
)


# ----------------------------
# Process Manager
# ----------------------------
class ProcessManager:
    def __init__(self):
        self.processes = []

    def start_process(self, command: list, name: str) -> Optional[subprocess.Popen]:
        try:
            process = subprocess.Popen(command, cwd=PROJECT_ROOT)
            self.processes.append(process)
            logging.info("%s started successfully.", name)
            return process
        except Exception as exc:
            logging.exception("Failed to start %s: %s", name, exc)
            return None

    def stop_all(self):
        for process in self.processes:
            process.terminate()
        logging.info("All subprocesses terminated.")


# ----------------------------
# Pipeline Tasks
# ----------------------------
def generate_data_loop():
    while True:
        try:
            generate_data_flow(num_batches=NUM_BATCHES_PER_CYCLE)
            logging.info("Next generation cycle in %s seconds.", GENERATION_INTERVAL_SECONDS)
            time.sleep(GENERATION_INTERVAL_SECONDS)

        except Exception as exc:
            logging.exception("Data generation failed: %s", exc)
            time.sleep(GENERATION_ERROR_WAIT_SECONDS)


def validate_data_loop():
    reader = MongoBatchReader()

    while True:
        try:
            for batch in reader.iterate_batches():
                batch_id = batch["batch_id"]
                logging.info("Processing batch %s from MongoDB", batch_id)
                process_batch_flow(batch)

        except Exception as exc:
            logging.exception("Validation loop error: %s", exc)
            time.sleep(5)


# ----------------------------
# Service Starters
# ----------------------------
def start_kafka_consumer(pm: ProcessManager):
    return pm.start_process(
        [sys.executable, "-m", "kafka_layer.kafka_consumer_to_mongo"],
        "Kafka Consumer",
    )


def start_data_generator_api(pm: ProcessManager):
    return pm.start_process(
        [
            sys.executable,
            "-m",
            "uvicorn",
            "dataset_generator.api:app",
            "--host",
            "0.0.0.0",
            "--port",
            "8001",
            "--reload",
        ],
        "Data Generator API",
    )


def start_dashboard(pm: ProcessManager) -> Tuple[Optional[subprocess.Popen], Optional[subprocess.Popen]]:
    backend = pm.start_process(
        [
            sys.executable,
            "-m",
            "uvicorn",
            "backend.backend:app",
            "--reload",
        ],
        "Backend API",
    )

    frontend = pm.start_process(
        [
            sys.executable,
            "-m",
            "streamlit",
            "run",
            "frontend/frontend.py",
        ],
        "Frontend Dashboard",
    )

    return backend, frontend


# ----------------------------
# Main Orchestrator
# ----------------------------
def main():
    pm = ProcessManager()

    # Start core services
    start_kafka_consumer(pm)
    time.sleep(3)

    start_data_generator_api(pm)
    time.sleep(3)

    start_dashboard(pm)

    # Start background workers
    threads = [
        threading.Thread(target=generate_data_loop, daemon=True),
        threading.Thread(target=validate_data_loop, daemon=True),
    ]

    for t in threads:
        t.start()

    logging.info("Full pipeline running (Kafka → Mongo → Processing → Dashboard)")

    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        logging.info("Shutting down pipeline...")
        pm.stop_all()


if __name__ == "__main__":
    main()