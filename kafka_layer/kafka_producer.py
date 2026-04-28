import json
from datetime import datetime

from quixstreams import Application

from config import Config


def build_batch_event(data: dict) -> dict:
    return {
        "timestamp": datetime.utcnow().isoformat(),
        "source": "healthcare_generator_api",
        "type": "raw_healthcare_batch",
        "batch_id": data.get("batch_id"),
        "payload": data,
    }


class KafkaBatchProducer:
    def __init__(self):
        self.app = Application(
            broker_address=Config.KAFKA_BROKER,
            loglevel=Config.KAFKA_LOG_LEVEL,
        )

    def publish_batch(self, data: dict):
        event = build_batch_event(data)

        with self.app.get_producer() as producer:
            producer.produce(
                topic=Config.KAFKA_TOPIC_RAW_BATCHES,
                key=data.get("batch_id", "healthcare-batch"),
                value=json.dumps(event),
            )
            producer.flush()

        return event
