"""
Prefect Flow 1: Generate synthetic healthcare data and publish to Kafka.

Schedule: Runs at regular intervals (e.g., every 5 minutes).
No external API calls — pure Python random generation.
"""

from datetime import datetime
from prefect import flow, task, get_run_logger

from data_generator.generator import generate_batch
from streaming.producer import publish_batch


@task(retries=3, retry_delay_seconds=30)
def generate_batch_task(batch_id: str, num_records: int = None) -> dict:
    """
    Generate a synthetic healthcare batch.

    Parameters
    ----------
    batch_id : str
        Unique identifier for this batch.
    num_records : int, optional
        Number of records. Uses generator default (10-20) if None.

    Returns
    -------
    dict
        {"batch_id": str, "records": [...]}
    """
    logger = get_run_logger()
    logger.info(f"Generating batch {batch_id}")

    batch = generate_batch(batch_id=batch_id, num_records=num_records)
    logger.info(f"Generated batch {batch_id} with {len(batch['records'])} records")

    return batch


@task(retries=3, retry_delay_seconds=30)
def publish_to_kafka_task(batch: dict, topic: str = None) -> None:
    """
    Publish a batch to the Kafka topic.

    Parameters
    ----------
    batch : dict
        Batch payload containing "batch_id" and "records".
    topic : str, optional
        Override Kafka topic. Uses env KAFKA_TOPIC if not provided.
    """
    logger = get_run_logger()
    batch_id = batch.get("batch_id", "unknown")

    logger.info(f"Publishing batch {batch_id} to Kafka")
    publish_batch(batch=batch, topic=topic)
    logger.info(f"Successfully published batch {batch_id} to Kafka")


@flow(name="generate_and_publish", log_prints=True)
def generate_and_publish(batch_id: str = None, num_records: int = None, topic: str = None):
    """
    Prefect flow: generate synthetic healthcare data and publish to Kafka.

    Parameters
    ----------
    batch_id : str, optional
        Batch identifier. Auto-generated with timestamp if not provided.
    num_records : int, optional
        Number of records per batch.
    topic : str, optional
        Override Kafka topic.
    """
    logger = get_run_logger()

    if batch_id is None:
        batch_id = f"batch_{datetime.now().strftime('%Y%m%d_%H%M%S')}"

    logger.info(f"=== Flow 1: generate_and_publish | batch_id={batch_id} ===")

    batch = generate_batch_task(batch_id=batch_id, num_records=num_records)
    publish_to_kafka_task(batch=batch, topic=topic)

    logger.info(f"=== Flow 1 completed for {batch_id} ===")


if __name__ == "__main__":
    generate_and_publish()
