from fastapi import FastAPI

from .dataset_generator_client import DatasetGeneratorClient
from kafka_layer.kafka_producer import KafkaBatchProducer

app = FastAPI()

dataset_generator_client = DatasetGeneratorClient()
kafka_batch_producer = KafkaBatchProducer()


@app.get("/")
def read_root():
    return {"message": "Welcome to the Healthcare Data Generator API"}


@app.get("/data")
def get_data():
    try:
        data = dataset_generator_client.generate_healthcare_data()
        kafka_batch_producer.publish_batch(data)

        return {
            "status": "success",
            "message": "Data generated and published to Kafka successfully",
            "data": data
        }

    except Exception as e:
        return {
            "status": "error",
            "message": str(e)
        }
