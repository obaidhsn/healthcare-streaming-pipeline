import json
import logging
from datetime import datetime
from typing import Dict, Any

from quixstreams import Application

from config import Config


# ----------------------------
# Kafka Producer Service
# ----------------------------
class KafkaBatchProducer:
    def __init__(self):
        self._validate_config()

        self.app = Application(
            broker_address=Config.KAFKA_BROKER,
            loglevel=Config.KAFKA_LOG_LEVEL,
        )

    # ----------------------------
    # Public method
    # ----------------------------
    def publish_batch(self, data: Dict[str, Any]) -> Dict[str, Any]:
        self._validate_data(data)

        event = self._build_event(data)

        try:
            with self.app.get_producer() as producer:
                producer.produce(
                    topic=Config.KAFKA_TOPIC_RAW_BATCHES,
                    key=self._get_message_key(data),
                    value=json.dumps(event),
                )
                producer.flush()

            logging.info(
                "Batch %s published to Kafka successfully",
                data.get("batch_id"),
            )

            return event

        except Exception as exc:
            logging.exception("Failed to publish batch to Kafka: %s", exc)
            raise RuntimeError(f"Kafka publish failed: {exc}") from exc

    # ----------------------------
    # Internal helpers
    # ----------------------------
    def _validate_config(self) -> None:
        if not Config.KAFKA_BROKER:
            raise RuntimeError("KAFKA_BROKER is missing in .env")
        if not Config.KAFKA_TOPIC_RAW_BATCHES:
            raise RuntimeError("KAFKA_TOPIC_RAW_BATCHES is missing in .env")

    def _validate_data(self, data: Dict[str, Any]) -> None:
        if not isinstance(data, dict):
            raise ValueError("Data must be a dictionary")

        if "batch_id" not in data:
            logging.warning("batch_id missing in data. Using default key.")

    def _build_event(self, data: Dict[str, Any]) -> Dict[str, Any]:
        return {
            "timestamp": datetime.utcnow().isoformat(),
            "source": "healthcare_generator_api",
            "type": "raw_healthcare_batch",
            "batch_id": data.get("batch_id"),
            "payload": data,
        }

    def _get_message_key(self, data: Dict[str, Any]) -> str:
        return data.get("batch_id", "healthcare-batch")