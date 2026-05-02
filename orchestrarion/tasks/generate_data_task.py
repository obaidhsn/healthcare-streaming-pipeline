"""Prefect task: call the data generator API."""
import requests
from prefect import task
from prefect.logging import get_run_logger

from config import Config


@task(name="generate-data-task", log_prints=True, retries=2, retry_delay_seconds=30)
def generate_data_task(num_batches: int = 1):
    logger = get_run_logger()
    generated_batch_ids = []

    logger.info(f"Starting data generation for {num_batches} batches")

    for _ in range(num_batches):
        response = requests.get(Config.DATA_API_URL, timeout=90)
        response.raise_for_status()

        payload = response.json()

        if payload.get("status") != "success":
            raise RuntimeError(payload.get("message", "API request failed"))

        data = payload["data"]
        batch_id = data["batch_id"]
        generated_batch_ids.append(batch_id)

        logger.info(f"Batch {batch_id} generated and published to Kafka successfully")

    return generated_batch_ids
