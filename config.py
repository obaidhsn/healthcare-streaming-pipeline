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

    GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
    OLLAMA_MODEL = os.getenv("OLLAMA_MODEL")
    OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL")

    DATA_API_HOST = os.getenv("DATA_API_HOST", "localhost")
    DATA_API_PORT = int(os.getenv("DATA_API_PORT", 8000))

    RAW_DATA_PATH = "Data/raw"
