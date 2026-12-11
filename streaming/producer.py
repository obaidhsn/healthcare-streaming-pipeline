"""
Kafka producer for publishing healthcare batch data.
Uses quixstreams v2 for modern streaming support.
"""

import os
import logging
from typing import Dict, Any

from quixstreams import Application
from dotenv import load_dotenv

load_dotenv()

logger = logging.getLogger(__name__)

KAFKA_BROKER = os.getenv("KAFKA_BROKER", "localhost:9092")
TOPIC_RAW = os.getenv("KAFKA_TOPIC_RAW", "healthcare_raw")
TOPIC_CLEAN = os.getenv("KAFKA_TOPIC_CLEAN", "healthcare_clean")
TOPIC_VALIDATED = os.getenv("KAFKA_TOPIC_VALIDATED", "healthcare_validated")


def get_app() -> Application:
    """Create and return a quixstreams Application instance."""
    app = Application(broker_address=KAFKA_BROKER)
    return app


def publish_batch(batch: Dict[str, Any], topic: str = TOPIC_RAW, producer=None) -> None:
    """
    Publish a single healthcare batch to Kafka using quixstreams.

    Parameters
    ----------
    batch : dict
        Must contain "batch_id" and "records" keys.
    topic : str
        Kafka topic name.
    producer : None
        Kept for API compatibility; quixstreams manages its own producer.
    """
    app = get_app()
    t = app.topic(topic, value_serializer="json")
    batch_id = batch.get("batch_id", "unknown")

    try:
        with app.get_producer() as producer:
            msg = t.serialize(key=str(batch_id), value=batch)
            producer.produce(
                topic=t.name,
                key=msg.key,
                value=msg.value,
                headers=msg.headers,
            )
            logger.info(f"Published batch {batch_id} to topic '{topic}'")
    except Exception as e:
        logger.error(f"Failed to publish batch: {e}")
        raise


def publish_batches(batches: list[Dict[str, Any]], topic: str = TOPIC_RAW) -> None:
    """
    Publish multiple batches using a shared producer for efficiency.

    Parameters
    ----------
    batches : list[dict]
        List of batch dicts to publish.
    topic : str
        Kafka topic name.
    """
    app = get_app()
    t = app.topic(topic, value_serializer="json")

    try:
        with app.get_producer() as producer:
            for batch in batches:
                batch_id = batch.get("batch_id", "unknown")
                msg = t.serialize(key=str(batch_id), value=batch)
                producer.produce(
                    topic=t.name,
                    key=msg.key,
                    value=msg.value,
                    headers=msg.headers,
                )
                logger.info(f"Published batch {batch_id} to topic '{topic}'")
            logger.info(f"Flushed {len(batches)} batches to Kafka")
    except Exception as e:
        logger.error(f"Failed to publish batches: {e}")
        raise


def publish_clean_batch(batch: Dict[str, Any]) -> None:
    """Publish a cleaned healthcare batch to the healthcare_clean topic."""
    publish_batch(batch, topic=TOPIC_CLEAN)


def publish_validated_batch(batch: Dict[str, Any]) -> None:
    """Publish a validated healthcare batch to the healthcare_validated topic."""
    publish_batch(batch, topic=TOPIC_VALIDATED)
