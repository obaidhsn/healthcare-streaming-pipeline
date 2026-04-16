from dotenv import load_dotenv
import os

load_dotenv(override=True)

class Config:
    INGESTION_API_URL = os.getenv("INGESTION_API_URL")

    POSTGRES_CONNECTION_STRING = os.getenv("POSTGRES_CONNECTION_STRING")

    GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
    OLLAMA_MODEL = os.getenv("OLLAMA_MODEL")
    OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL")

    DATA_API_URL = os.getenv("DATA_API_URL", "http://localhost:8001/data")

    RAW_DATA_PATH = "data/raw"
    PROCESSED_DATA_PATH = "data/processed"
