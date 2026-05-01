from dotenv import load_dotenv
import os

load_dotenv(override=True)

class Config:
    INGESTION_API_URL = os.getenv("INGESTION_API_URL")

    POSTGRES_CONFIG = {
        "host": os.getenv("POSTGRES_HOST"),
        "port": int(os.getenv("POSTGRES_PORT", 5432)),
        "database": os.getenv("POSTGRES_DB"),
        "user": os.getenv("POSTGRES_USER"),
        "password": os.getenv("POSTGRES_PASSWORD")
    }

    POSTGRESQL_URL = os.getenv('POSTGRES_CONNECTION_STRING')

    DATA_API_HOST = os.getenv("DATA_API_HOST", "localhost")
    DATA_API_PORT = int(os.getenv("DATA_API_PORT", 8000))

    RAW_DATA_PATH = os.getenv("RAW_DATA_PATH", "data/raw")
    PROCESSED_DATA_PATH = os.getenv("PROCESSED_DATA_PATH", "data/processed")
    VALIDATION_RESULTS_PATH = os.getenv("VALIDATION_RESULTS_PATH", "validation/results")

    # Kafka
    KAFKA_BROKER = os.getenv("KAFKA_BROKER", "localhost:9092")
    KAFKA_TOPIC = os.getenv("KAFKA_TOPIC", "healthcare_raw")
    KAFKA_TOPIC_RAW = os.getenv("KAFKA_TOPIC_RAW", "healthcare_raw")
    KAFKA_TOPIC_CLEAN = os.getenv("KAFKA_TOPIC_CLEAN", "healthcare_clean")
    KAFKA_TOPIC_VALIDATED = os.getenv("KAFKA_TOPIC_VALIDATED", "healthcare_validated")
    KAFKA_CONSUMER_GROUP = os.getenv("KAFKA_CONSUMER_GROUP", "healthcare_pipeline_group")

    # Prefect
    PREFECT_API_URL = os.getenv("PREFECT_API_URL", "http://localhost:4200/api")
    PREFECT_WORK_POOL = os.getenv("PREFECT_WORK_POOL", "docker-pool")
    GENERATE_INTERVAL_SECONDS = int(os.getenv("GENERATE_INTERVAL_SECONDS", "300"))
    PROCESS_INTERVAL_SECONDS = int(os.getenv("PROCESS_INTERVAL_SECONDS", "300"))
