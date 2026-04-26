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

    RAW_DATA_PATH = "Data/raw"
