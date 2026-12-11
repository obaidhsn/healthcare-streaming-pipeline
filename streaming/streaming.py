"""
Standalone streaming utility for testing Kafka producer/consumer with quixstreams.
For production, use Prefect flows defined in orchestration/flows/.
"""

import os
import time
import logging
from dotenv import load_dotenv

from data_generator.generator import generate_batch
from streaming.producer import publish_batch
from streaming.consumer import consume_batches_iter

load_dotenv()

logger = logging.getLogger(__name__)

KAFKA_BROKER = os.getenv("KAFKA_BROKER", "localhost:9092")
TOPIC_NAME = os.getenv("KAFKA_TOPIC", "healthcare_raw")
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
POLL_INTERVAL = int(os.getenv("POLL_INTERVAL", "5"))


def main():
    logging.basicConfig(
        level=getattr(logging, LOG_LEVEL.upper(), logging.INFO),
        format="%(asctime)s | %(levelname)s | %(message)s"
    )

    logger.info("Starting standalone streaming producer...")
    logger.info(f"Broker: {KAFKA_BROKER}, Topic: {TOPIC_NAME}, Interval: {POLL_INTERVAL}s")

    try:
        while True:
            batch = generate_batch()
            publish_batch(batch, topic=TOPIC_NAME)
            time.sleep(POLL_INTERVAL)
    except KeyboardInterrupt:
        logger.info("Stopping producer gracefully...")


def consume_main():
    """Standalone consumer for testing."""
    logging.basicConfig(
        level=getattr(logging, LOG_LEVEL.upper(), logging.INFO),
        format="%(asctime)s | %(levelname)s | %(message)s"
    )

    logger.info("Starting standalone streaming consumer...")
    for batch in consume_batches_iter(max_messages=10):
        batch_id = batch.get("batch_id", "unknown")
        record_count = len(batch.get("records", []))
        logger.info(f"Received batch {batch_id} with {record_count} records")


if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1 and sys.argv[1] == "consume":
        consume_main()
    else:
        main()
