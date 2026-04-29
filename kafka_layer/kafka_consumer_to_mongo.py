import json
import logging
from typing import Any, Dict

from pymongo import MongoClient
from quixstreams import Application

from config import Config


POLL_TIMEOUT_SECONDS = 1.0
AUTO_OFFSET_RESET = "earliest"


# ----------------------------
# Utility functions
# ----------------------------
def decode_bytes(value: Any) -> str | None:
    if value is None:
        return None

    if isinstance(value, bytes):
        return value.decode("utf-8", errors="replace")

    return str(value)


def parse_json_message(raw_value: Any) -> Dict[str, Any]:
    decoded_value = decode_bytes(raw_value)
    return json.loads(decoded_value)


# ----------------------------
# MongoDB Handler
# ----------------------------
class MongoHandler:
    def __init__(self):
        if not Config.MONGODB_URI:
            raise RuntimeError("MONGODB_URI is missing in .env")

        self.client = MongoClient(Config.MONGODB_URI)
        self.db = self.client[Config.MONGODB_DB_NAME]
        self.collection = self.db[Config.MONGODB_COLLECTION]

    def insert_batch(self, event: Dict[str, Any]) -> Dict[str, Any]:
        payload = event.get("payload", {})

        document = {
            "batch_id": payload.get("batch_id"),
            "records": payload.get("records", []),
            "stored_at": event.get("timestamp"),
            "source": event.get("source"),
            "type": event.get("type"),
        }

        self.collection.insert_one(document)
        return document


# ----------------------------
# Kafka Consumer Service
# ----------------------------
class KafkaConsumerService:
    def __init__(self):
        self.app = Application(
            broker_address=Config.KAFKA_BROKER,
            consumer_group=Config.KAFKA_CONSUMER_GROUP,
            auto_offset_reset=AUTO_OFFSET_RESET,
            loglevel=Config.KAFKA_LOG_LEVEL,
        )

        self.mongo_handler = MongoHandler()

    def start(self):
        logging.info("Connecting to Kafka broker at %s", Config.KAFKA_BROKER)
        logging.info("Using consumer group '%s'", Config.KAFKA_CONSUMER_GROUP)
        logging.info("Subscribing to topic '%s'", Config.KAFKA_TOPIC_RAW_BATCHES)

        with self.app.get_consumer(auto_commit_enable=True) as consumer:
            consumer.subscribe(topics=[Config.KAFKA_TOPIC_RAW_BATCHES])
            self._consume_loop(consumer)

    def _consume_loop(self, consumer):
        while True:
            try:
                msg = consumer.poll(timeout=POLL_TIMEOUT_SECONDS)

                if msg is None:
                    return  # No message → continue polling

                if msg.error():
                    logging.error("Kafka consumer error: %s", msg.error())
                    return

                self._process_message(msg)
                consumer.store_offsets(message=msg)

            except KeyboardInterrupt:
                logging.info("Consumer stopped by user.")
                break

            except Exception as exc:
                logging.exception("Error processing message: %s", exc)

    def _process_message(self, msg):
        event = parse_json_message(msg.value())
        document = self.mongo_handler.insert_batch(event)

        logging.info(
            "Batch %s stored in MongoDB successfully",
            document.get("batch_id"),
        )


# ----------------------------
# Entry point
# ----------------------------
def main():
    consumer_service = KafkaConsumerService()
    consumer_service.start()


if __name__ == "__main__":
    logging.basicConfig(
        level=getattr(logging, Config.KAFKA_LOG_LEVEL.upper(), logging.INFO),
        format="%(asctime)s | %(levelname)s | %(message)s",
    )

    main()