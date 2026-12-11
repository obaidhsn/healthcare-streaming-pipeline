"""
Kafka consumer for reading healthcare batch data.
Uses quixstreams v2 for modern streaming support.
"""

import os
import json
import logging
from typing import Dict, Any, Iterator, Optional

from quixstreams import Application
from dotenv import load_dotenv

load_dotenv()

logger = logging.getLogger(__name__)

KAFKA_BROKER = os.getenv("KAFKA_BROKER", "localhost:9092")
TOPIC_NAME = os.getenv("KAFKA_TOPIC", "healthcare_raw")
CONSUMER_GROUP = os.getenv("KAFKA_CONSUMER_GROUP", "healthcare_pipeline_group")


def decode_bytes(value):
    """Convert Kafka bytes to a UTF-8 string when needed."""
    if value is None:
        return None
    if isinstance(value, bytes):
        return value.decode("utf-8", errors="replace")
    return str(value)


def parse_json_message(raw_value):
    """Parse the Kafka message value from bytes/string into a Python dictionary."""
    decoded_value = decode_bytes(raw_value)
    return json.loads(decoded_value)


def get_app(topic: str, group_id: str) -> Application:
    """Create a quixstreams Application configured for consumption."""
    app = Application(
        broker_address=KAFKA_BROKER,
        consumer_group=group_id,
        auto_offset_reset="earliest",
    )
    return app


def consume_batch(
    topic: str = TOPIC_NAME,
    group_id: str = CONSUMER_GROUP,
    timeout_ms: int = 30000,
    max_records: int = 1,
) -> Optional[Dict[str, Any]]:
    """
    Consume a single batch from Kafka.

    Parameters
    ----------
    topic : str
        Topic to consume from.
    group_id : str
        Consumer group ID.
    timeout_ms : int
        Poll timeout in milliseconds.
    max_records : int
        Ignored — quixstreams returns one message per poll. Kept for API compat.

    Returns
    -------
    dict or None
        The consumed batch payload, or None if no message received within timeout.
    """
    app = get_app(topic, group_id)

    try:
        with app.get_consumer(auto_commit_enable=True) as consumer:
            consumer.subscribe([topic])
            msg = consumer.poll(timeout=timeout_ms / 1000.0)

            if msg is None:
                logger.warning(f"No messages received within {timeout_ms}ms timeout")
                return None

            if msg.error():
                logger.error("Kafka consumer error: %s", msg.error())
                return None

            message_key = decode_bytes(msg.key())
            batch = parse_json_message(msg.value())
            batch_id = batch.get("batch_id", "unknown")
            logger.info(
                "Consumed batch %s from topic '%s' partition %s offset %s (key=%s)",
                batch_id, topic, msg.partition(), msg.offset(), message_key,
            )
            consumer.store_offsets(message=msg)
            return batch
    except Exception as e:
        logger.error(f"Error consuming batch: {e}")
        raise


def consume_batches(
    topic: str = TOPIC_NAME,
    group_id: str = CONSUMER_GROUP,
    timeout_ms: int = 30000,
    max_records: int = 100,
) -> list[Dict[str, Any]]:
    """
    Consume multiple batches from Kafka in a single poll window.

    Parameters
    ----------
    topic : str
        Topic to consume from.
    group_id : str
        Consumer group ID.
    timeout_ms : int
        Poll timeout in milliseconds.
    max_records : int
        Maximum records to fetch per poll.

    Returns
    -------
    list[dict]
        List of consumed batch payloads.
    """
    app = get_app(topic, group_id)
    batches = []

    try:
        with app.get_consumer(auto_commit_enable=True) as consumer:
            consumer.subscribe([topic])
            timeout_s = timeout_ms / 1000.0

            while len(batches) < max_records:
                msg = consumer.poll(timeout=timeout_s if not batches else 1.0)
                if msg is None:
                    break

                if msg.error():
                    logger.error("Kafka consumer error: %s", msg.error())
                    continue

                message_key = decode_bytes(msg.key())
                batch = parse_json_message(msg.value())
                batch_id = batch.get("batch_id", "unknown")
                logger.info(
                    "Consumed batch %s from topic '%s' partition %s offset %s (key=%s)",
                    batch_id, topic, msg.partition(), msg.offset(), message_key,
                )
                batches.append(batch)
                consumer.store_offsets(message=msg)

            if batches:
                logger.info("Processed %s batches", len(batches))
            else:
                logger.warning(f"No messages received within {timeout_ms}ms timeout")

            return batches
    except Exception as e:
        logger.error(f"Error consuming batches: {e}")
        raise


def consume_batches_iter(
    topic: str = TOPIC_NAME,
    group_id: str = CONSUMER_GROUP,
    max_messages: Optional[int] = None,
) -> Iterator[Dict[str, Any]]:
    """
    Consume batches from Kafka as an iterator (for continuous streaming).

    Parameters
    ----------
    topic : str
        Topic to consume from.
    group_id : str
        Consumer group ID.
    max_messages : int, optional
        Maximum number of messages to yield. None means infinite.

    Yields
    ------
    dict
        Individual batch payloads.
    """
    app = get_app(topic, group_id)
    count = 0

    try:
        with app.get_consumer(auto_commit_enable=True) as consumer:
            consumer.subscribe([topic])
            while max_messages is None or count < max_messages:
                msg = consumer.poll(timeout=5.0)
                if msg is None:
                    continue

                if msg.error():
                    logger.error("Kafka consumer error: %s", msg.error())
                    continue

                message_key = decode_bytes(msg.key())
                batch = parse_json_message(msg.value())
                batch_id = batch.get("batch_id", "unknown")
                logger.info(
                    "Streamed batch %s from topic '%s' partition %s offset %s (key=%s)",
                    batch_id, topic, msg.partition(), msg.offset(), message_key,
                )
                yield batch
                count += 1
                consumer.store_offsets(message=msg)
    except Exception as e:
        logger.error(f"Error in streaming consumer: {e}")
        raise
    finally:
        logger.info(f"Kafka consumer closed after processing {count} messages")
