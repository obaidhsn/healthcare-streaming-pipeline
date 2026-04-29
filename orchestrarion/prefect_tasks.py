import pandas as pd
import requests
from typing import List, Tuple, Dict, Any

from prefect import task
from prefect.logging import get_run_logger

from config import Config
from storage.postgresql_handler import PostgreSQLHandler
from transformations.transformations import clean_healthcare_data
from validation.validation_after_transformation import DataValidator as AfterValidator
from validation.validation_before_transformation import DataValidator as BeforeValidator


# ----------------------------
# Helpers
# ----------------------------
def fetch_api_data(url: str) -> Dict[str, Any]:
    response = requests.get(url, timeout=1200)
    response.raise_for_status()

    payload = response.json()
    if payload.get("status") != "success":
        raise RuntimeError(payload.get("message", "API request failed"))

    return payload["data"]


def log_step(logger, message: str):
    logger.info(message)


# ----------------------------
# Tasks
# ----------------------------
@task(name="generate-data-task", retries=2, retry_delay_seconds=30)
def generate_data_task(num_batches: int = 1) -> List[str]:
    logger = get_run_logger()
    batch_ids: List[str] = []

    log_step(logger, f"Generating {num_batches} batch(es)")

    for _ in range(num_batches):
        data = fetch_api_data(Config.DATA_API_URL)

        batch_id = data.get("batch_id")
        batch_ids.append(batch_id)

        log_step(logger, f"Batch {batch_id} generated successfully")

    return batch_ids


@task(name="validate-before-task")
def validate_before_task(df: pd.DataFrame, batch_id: str) -> pd.DataFrame:
    logger = get_run_logger()

    validator = BeforeValidator()
    results = validator.validate_and_save(df, batch_id)

    log_step(logger, f"Before-validation completed for {batch_id}")
    return results


@task(name="transform-data-task")
def transform_data_task(df: pd.DataFrame, batch_id: str) -> pd.DataFrame:
    logger = get_run_logger()

    clean_df = clean_healthcare_data(df)

    log_step(logger, f"Transformation completed for {batch_id} | rows={len(clean_df)}")
    return clean_df


@task(name="validate-after-task")
def validate_after_task(
    df: pd.DataFrame, batch_id: str
) -> Tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    logger = get_run_logger()

    validator = AfterValidator()
    results, passed_df, quarantine_df = validator.validate_and_save(df, batch_id)

    log_step(
        logger,
        f"After-validation completed for {batch_id} | "
        f"passed={len(passed_df)} quarantined={len(quarantine_df)}",
    )

    return results, passed_df, quarantine_df


@task(name="load-to-neon-task")
def load_to_neon_task(df: pd.DataFrame, batch_id: str) -> int:
    logger = get_run_logger()

    if df.empty:
        log_step(logger, f"No rows to load for {batch_id}")
        return 0

    pg = PostgreSQLHandler(Config.NEON_DB_URL)
    pg.insert_dataframe(df, table_name=Config.NEON_TABLE_NAME)

    loaded = len(df)
    log_step(logger, f"Loaded {loaded} rows to NeonDB for {batch_id}")

    return loaded