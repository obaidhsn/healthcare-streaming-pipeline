import os
import json
import time
import logging
from datetime import datetime
from typing import Dict, Any

from dotenv import load_dotenv
from quixstreams import Application

# ----------------------------- #
# IMPORT GENERATOR
# ----------------------------- #
from your_module import generate_healthcare_data   # <-- change this

# ============================= #
# CONFIG
# ============================= #
load_dotenv()

KAFKA_BROKER = os.getenv("KAFKA_BROKER", "localhost:9092")
TOPIC_NAME   = os.getenv("KAFKA_TOPIC", "healthcare_data")
LOG_LEVEL    = os.getenv("LOG_LEVEL", "DEBUG")
POLL_INTERVAL = int(os.getenv("POLL_INTERVAL", "5"))

# ============================= #
# EVENT BUILDER
# ============================= #
def build_event(data: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "timestamp": datetime.utcnow().isoformat(),
        "source": "gemini_pipeline",
        "type": "healthcare_record",
        "payload": data
    }

# ============================= #
# GENERATOR LAYER
# ============================= #
def fetch_data(prompt: str) -> Dict[str, Any]:
    return generate_healthcare_data(prompt)

# ============================= #
# PUBLISHER LAYER
# ============================= #
class KafkaPublisher:
    def __init__(self, broker: str, topic: str):
        self.app = Application(
            broker_address=broker,
            loglevel=LOG_LEVEL
        )
        self.topic = topic
        self._producer = None

    def __enter__(self):
        self._producer = self.app.get_producer()
        self._producer.__enter__()
        return self

    def __exit__(self, exc_type, exc, tb):
        if self._producer:
            self._producer.__exit__(exc_type, exc, tb)

    def publish(self, event: Dict[str, Any], key: str = "healthcare"):
        self._producer.produce(
            topic=self.topic,
            key=key,
            value=json.dumps(event)
        )
        self._producer.poll(0)  # non-blocking

    def flush(self):
        self._producer.flush()

# ============================= #
# PIPELINE ORCHESTRATOR
# ============================= #
class HealthcarePipeline:
    def __init__(self, publisher: KafkaPublisher, interval: int):
        self.publisher = publisher
        self.interval = interval

    def run_once(self, prompt: str):
        data = fetch_data(prompt)
        event = build_event(data)

        logging.debug("Generated event: %s", event)

        self.publisher.publish(event)

    def run_forever(self, prompt: str):
        while True:
            try:
                self.run_once(prompt)
                time.sleep(self.interval)

            except KeyboardInterrupt:
                logging.info("Stopping pipeline gracefully...")
                break

            except Exception as e:
                logging.exception("Pipeline error: %s", e)
                time.sleep(self.interval)

# ============================= #
# ENTRY POINT
# ============================= #
def main():
    logging.basicConfig(
        level=getattr(logging, LOG_LEVEL.upper(), logging.INFO),
        format="%(asctime)s | %(levelname)s | %(message)s"
    )

    prompt = "Generate structured healthcare patient JSON data"

    with KafkaPublisher(KAFKA_BROKER, TOPIC_NAME) as publisher:
        pipeline = HealthcarePipeline(publisher, POLL_INTERVAL)
        pipeline.run_forever(prompt)

        # ensure delivery before exit
        publisher.flush()

# ============================= #
if __name__ == "__main__":
    main()
