"""Prefect task: save quarantined rows to MongoDB."""
import math
import pandas as pd
from prefect import task
from prefect.logging import get_run_logger
from pymongo import MongoClient
from datetime import datetime, timezone

from config import Config


def _get_mongo_client():
    if not Config.MONGODB_URI:
        raise RuntimeError("MONGODB_URI is missing in .env")
    return MongoClient(Config.MONGODB_URI)


def _sanitize_record(record: dict) -> dict:
    """Convert NaT, NaN, and non-serializable types to MongoDB-safe values."""
    clean = {}
    for k, v in record.items():
        if v is pd.NaT or (isinstance(v, float) and math.isnan(v)):
            clean[k] = None
        elif hasattr(v, "isoformat"):  # datetime / Timestamp
            clean[k] = v.isoformat()
        elif hasattr(v, "item"):  # numpy scalar (int64, float64, etc.)
            clean[k] = v.item()
        else:
            clean[k] = v
    return clean


@task(name="save-quarantine-to-mongo-task", log_prints=True)
def save_quarantine_to_mongo_task(quarantine_df: pd.DataFrame, batch_id: str):
    logger = get_run_logger()

    if quarantine_df.empty:
        logger.info(f"No quarantine rows to save for {batch_id}")
        return 0

    client = _get_mongo_client()
    db = client[Config.MONGODB_DB_NAME]
    collection = db[Config.MONGODB_QUARANTINE_COLLECTION]

    records = [_sanitize_record(r) for r in quarantine_df.to_dict(orient="records")]
    document = {
        "batch_id": batch_id,
        "quarantined_records": records,
        "quarantine_reasons": quarantine_df.get("quarantine_reason", "").unique().tolist(),
        "created_at": datetime.now(timezone.utc).isoformat(),
    }

    collection.insert_one(document)
    logger.info(f"Saved {len(records)} quarantine rows to MongoDB for {batch_id}")
    client.close()
    return len(records)
