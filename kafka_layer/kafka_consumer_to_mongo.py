import json
import logging

from pymongo import MongoClient
from quixstreams import Application

from config import Config


POLL_TIMEOUT_SECONDS = 1.0
AUTO_OFFSET_RESET = "earliest"


def decode_bytes(value):
    if value is None:
        return None

    if isinstance(value, bytes):
        return value.decode("utf-8", errors="replace")

    return str(value)


def parse_json_message(raw_value):
    decoded_value = decode_bytes(raw_value)
    return json.loads(decoded_value)


from datetime import datetime, timezone

def insert_batch_into_mongo(collection, event: dict):
    payload = event.get("payload", {})

    document = {
        "batch_id": payload.get("batch_id"),
        "records": payload.get("records", []),
        "stored_at": event.get("timestamp"),
        "created_at": datetime.now(timezone.utc).isoformat(),
        "source": event.get("source"),
        "type": event.get("type"),
    }

    collection.insert_one(document)
    return document


def main():
    if not Config.MONGODB_URI:
        raise RuntimeError("MONGODB_URI is missing in .env")

    app = Application(
        broker_address=Config.KAFKA_BROKER,
        consumer_group=Config.KAFKA_CONSUMER_GROUP,
        auto_offset_reset=AUTO_OFFSET_RESET,
        loglevel=Config.KAFKA_LOG_LEVEL,
    )

    mongo_client = MongoClient(Config.MONGODB_URI)
    mongo_db = mongo_client[Config.MONGODB_DB_NAME]
    mongo_collection = mongo_db[Config.MONGODB_COLLECTION]

    logging.info("Connecting to Kafka broker at %s", Config.KAFKA_BROKER)
    logging.info("Using consumer group '%s'", Config.KAFKA_CONSUMER_GROUP)
    logging.info("Subscribing to topic '%s'", Config.KAFKA_TOPIC_RAW_BATCHES)

    with app.get_consumer(auto_commit_enable=True) as consumer:
        consumer.subscribe(topics=[Config.KAFKA_TOPIC_RAW_BATCHES])

        while True:
            try:
                msg = consumer.poll(timeout=POLL_TIMEOUT_SECONDS)

                if msg is None:
                    continue

                if msg.error():
                    logging.error("Kafka consumer error: %s", msg.error())
                    continue

                event = parse_json_message(msg.value())
                document = insert_batch_into_mongo(mongo_collection, event)

                logging.info(
                    "Batch %s consumed from Kafka and stored in MongoDB successfully",
                    document["batch_id"],
                )

                consumer.store_offsets(message=msg)

            except KeyboardInterrupt:
                logging.info("Interrupted by user. Stopping Kafka consumer gracefully.")
                break

            except Exception as exc:
                logging.exception("Unexpected error while consuming from Kafka: %s", exc)


if __name__ == "__main__":
    logging.basicConfig(
        level=getattr(logging, Config.KAFKA_LOG_LEVEL.upper(), logging.INFO),
        format="%(asctime)s | %(levelname)s | %(message)s",
    )

    main()
