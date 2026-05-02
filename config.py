from dotenv import load_dotenv
import os

load_dotenv(override=True)

class Config:
    GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
    OLLAMA_MODEL = os.getenv("OLLAMA_MODEL")
    OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL")

    DATA_API_URL = os.getenv("DATA_API_URL", "http://localhost:8001/data")
    DATA_GENERATION_MODE = os.getenv("DATA_GENERATION_MODE", "api")

    KAFKA_BROKER = os.getenv("KAFKA_BROKER", "localhost:9092")
    KAFKA_TOPIC_RAW_BATCHES = os.getenv("KAFKA_TOPIC_RAW_BATCHES", "raw_healthcare_batches")
    KAFKA_CONSUMER_GROUP = os.getenv("KAFKA_CONSUMER_GROUP", "mongo-batch-writer")
    KAFKA_LOG_LEVEL = os.getenv("KAFKA_LOG_LEVEL", "INFO")

    MONGODB_URI = os.getenv("MONGODB_URI")
    MONGODB_DB_NAME = os.getenv("MONGODB_DB_NAME", "deprojectgroup1")
    MONGODB_COLLECTION = os.getenv("MONGODB_COLLECTION", "raw_healthcare_batches")

    NEON_DB_URL = os.getenv("NEON_DB_URL")
    NEON_TABLE_NAME = os.getenv("NEON_TABLE_NAME", "healthcare_data")
