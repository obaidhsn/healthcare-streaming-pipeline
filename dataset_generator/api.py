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
        print("Received request to generate healthcare data.")
        data = dataset_generator_client.generate_healthcare_data()
        print(f"Data generated successfully with batch_id: {data.get('batch_id')}")
        kafka_batch_producer.publish_batch(data)
        print(f"Data published to Kafka successfully for batch_id: {data.get('batch_id')}")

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
