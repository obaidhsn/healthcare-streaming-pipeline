import subprocess
import sys
import threading
import time
from pathlib import Path

from ingestion_from_mongo.fetch_mongo_data import MongoBatchReader
from orchestrarion.prefect_flows import generate_data_flow, process_batch_flow


PROJECT_ROOT = Path(__file__).resolve().parent
NUM_BATCHES_PER_CYCLE = 1
GENERATION_INTERVAL_SECONDS = 0.5
GENERATION_ERROR_WAIT_SECONDS = 10


def generate_data(
    num_batches=NUM_BATCHES_PER_CYCLE,
    sleep_seconds=GENERATION_INTERVAL_SECONDS,
    error_wait_seconds=GENERATION_ERROR_WAIT_SECONDS,
):
    while True:
        try:
            generate_data_flow(num_batches=num_batches)
            print(f"Waiting {sleep_seconds} seconds before next data generation cycle.")
            time.sleep(sleep_seconds)

        except Exception as e:
            print(f"Data Generation Error: {e}")
            print(f"Waiting {error_wait_seconds} seconds before retrying data generation.")
            time.sleep(error_wait_seconds)


def validate_data():
    try:
        reader = MongoBatchReader()

        for batch in reader.iterate_batches():
            batch_id = batch["batch_id"]
            print(f"Batch {batch_id}: Data fetched from MongoDB successfully.")
            process_batch_flow(batch)

    except Exception as e:
        print(f"Validation Error: {e}")


def run_analytics_dashboard():
    try:
        backend_process = subprocess.Popen(
            [
                sys.executable,
                "-m",
                "uvicorn",
                "backend.backend:app",
                "--reload",
            ],
            cwd=PROJECT_ROOT,
        )

        frontend_process = subprocess.Popen(
            [
                sys.executable,
                "-m",
                "streamlit",
                "run",
                "frontend/frontend.py",
            ],
            cwd=PROJECT_ROOT,
        )

        print("Backend and frontend started successfully.")
        return backend_process, frontend_process

    except Exception as e:
        print(f"Dashboard Start Error: {e}")


def run_data_generator_api():
    try:
        api_process = subprocess.Popen(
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
            cwd=PROJECT_ROOT,
        )

        print("Data generator API started successfully.")
        return api_process

    except Exception as e:
        print(f"Data Generator API Start Error: {e}")


def run_kafka_consumer():
    try:
        consumer_process = subprocess.Popen(
            [
                sys.executable,
                "-m",
                "kafka_layer.kafka_consumer_to_mongo",
            ],
            cwd=PROJECT_ROOT,
        )

        print("Kafka consumer started successfully.")
        return consumer_process

    except Exception as e:
        print(f"Kafka Consumer Start Error: {e}")


if __name__ == "__main__":
    # run_kafka_consumer()
    # time.sleep(3)

    # run_data_generator_api()
    # time.sleep(3)

    generate_data(num_batches=NUM_BATCHES_PER_CYCLE,
                  sleep_seconds=GENERATION_INTERVAL_SECONDS,
                  error_wait_seconds=GENERATION_ERROR_WAIT_SECONDS)

    # generation_thread = threading.Thread(
    #     target=generate_data,
    #     kwargs={
    #         "num_batches": NUM_BATCHES_PER_CYCLE,
    #         "sleep_seconds": GENERATION_INTERVAL_SECONDS,
    #         "error_wait_seconds": GENERATION_ERROR_WAIT_SECONDS,
    #     },
    #     daemon=True,
    # )
    # validation_thread = threading.Thread(
    #     target=validate_data,
    #     daemon=True,
    # )
    # dashboard_thread = threading.Thread(
    #     target=run_analytics_dashboard,
    #     daemon=True,
    # )

    # dashboard_thread.start()
    # validation_thread.start()
    # generation_thread.start()

    # print("Mongo fetch, validation, transformation, and Neon load testing is running.")

    # time.sleep(5)
