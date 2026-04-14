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

    RAW_DATA_PATH = "Data/raw"
