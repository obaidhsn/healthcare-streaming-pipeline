from dotenv import load_dotenv
import os

load_dotenv(override=True)

class Config:
    GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
    OLLAMA_MODEL = os.getenv("OLLAMA_MODEL")
    OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL")

    DATA_API_URL = os.getenv("DATA_API_URL", "http://localhost:8001/data")
    API_REQUEST_TIMEOUT = 30

    KAFKA_BROKER = os.getenv("KAFKA_BROKER", "localhost:9092")
    KAFKA_TOPIC_RAW_BATCHES = os.getenv("KAFKA_TOPIC_RAW_BATCHES", "raw_healthcare_batches")
    KAFKA_CONSUMER_GROUP = os.getenv("KAFKA_CONSUMER_GROUP", "mongo-batch-writer")
    KAFKA_LOG_LEVEL = os.getenv("KAFKA_LOG_LEVEL", "INFO")

    MONGODB_URI = os.getenv("MONGODB_URI")
    MONGODB_DB_NAME = os.getenv("MONGODB_DB_NAME", "deprojectgroup1")
    MONGODB_COLLECTION = os.getenv("MONGODB_COLLECTION", "raw_healthcare_batches")
    MONGODB_QUARANTINE_COLLECTION = os.getenv("MONGODB_QUARANTINE_COLLECTION", "quarantine_batches")
    MONGODB_VALIDATION_SUMMARIES_COLLECTION = os.getenv("MONGODB_VALIDATION_SUMMARIES_COLLECTION", "validation_summaries")

    NEON_DB_URL = os.getenv("NEON_DB_URL")
    NEON_PROCESSED_TABLE = os.getenv("NEON_PROCESSED_TABLE", "processed_healthcare_data")
    NEON_DEMOGRAPHICS_TABLE = os.getenv("NEON_DEMOGRAPHICS_TABLE", "demographics")
    NEON_DIAGNOSIS_TABLE = os.getenv("NEON_DIAGNOSIS_TABLE", "diagnosis")
    NEON_VITALS_TABLE = os.getenv("NEON_VITALS_TABLE", "vitals")
    NEON_TABLE_NAME = os.getenv("NEON_TABLE_NAME", "healthcare_data") 
