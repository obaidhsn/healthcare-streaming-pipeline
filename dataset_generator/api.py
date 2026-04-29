from fastapi import FastAPI, HTTPException

from .dataset_generator_client import DatasetGeneratorClient
from kafka_layer.kafka_producer import KafkaBatchProducer

app = FastAPI(title="Healthcare Data Generator API")


# 🔹 Dependency functions (better than global objects)
def get_dataset_generator():
    return DatasetGeneratorClient()


def get_kafka_producer():
    return KafkaBatchProducer()


@app.get("/")
def read_root():
    return {"message": "Welcome to the Healthcare Data Generator API"}


@app.get("/data")
def generate_and_publish_data():
    dataset_generator = get_dataset_generator()
    kafka_producer = get_kafka_producer()

    try:
        # Step 1: Generate data
        data = dataset_generator.generate_healthcare_data()

        # Step 2: Publish to Kafka
        event = kafka_producer.publish_batch(data)

        # Step 3: Return response
        return {
            "status": "success",
            "message": "Data generated and published to Kafka successfully",
            "batch_id": data.get("batch_id"),
            "event_timestamp": event.get("timestamp"),
        }

    except Exception as exc:
        # Better error handling
        raise HTTPException(
            status_code=500,
            detail=f"Failed to generate or publish data: {str(exc)}"
        )