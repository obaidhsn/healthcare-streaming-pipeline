import pandas as pd
import requests
from prefect import task
from prefect.logging import get_run_logger

from config import Config
from storage.postgresql_handler import PostgreSQLHandler
from transformations.transformations import clean_healthcare_data
from validation.validation_after_transformation import DataValidator as AfterTransformationValidator
from validation.validation_before_transformation import DataValidator as BeforeTransformationValidator


@task(name="generate-data-task", log_prints=True, retries=2, retry_delay_seconds=30)
def generate_data_task(num_batches: int = 1):
    logger = get_run_logger()
    generated_batch_ids = []

    logger.info(f"Starting data generation for {num_batches} batches")

    for _ in range(num_batches):
        response = requests.get(Config.DATA_API_URL, timeout=1200)
        response.raise_for_status()

        payload = response.json()

        if payload.get("status") != "success":
            raise RuntimeError(payload.get("message", "API request failed"))

        data = payload["data"]
        batch_id = data["batch_id"]
        generated_batch_ids.append(batch_id)

        logger.info(f"Batch {batch_id} generated and stored in MongoDB successfully")

    return generated_batch_ids


@task(name="validate-before-task", log_prints=True)
def validate_before_task(df: pd.DataFrame, batch_id: str):
    logger = get_run_logger()
    validator = BeforeTransformationValidator()
    validation_results = validator.validate_and_save(df, batch_id)

    logger.info(f"Before-transformation validation completed for {batch_id}")
    return validation_results


@task(name="transform-data-task", log_prints=True)
def transform_data_task(df: pd.DataFrame, batch_id: str):
    logger = get_run_logger()
    clean_df = clean_healthcare_data(df)

    logger.info(f"Transformation completed for {batch_id} with {len(clean_df)} rows")
    return clean_df


@task(name="validate-after-task", log_prints=True)
def validate_after_task(df: pd.DataFrame, batch_id: str):
    logger = get_run_logger()
    validator = AfterTransformationValidator()
    validation_results, passed_df, quarantine_df = validator.validate_and_save(df, batch_id)

    logger.info(
        f"After-transformation validation completed for {batch_id} | "
        f"passed_rows={len(passed_df)} | quarantined_rows={len(quarantine_df)}"
    )
    return validation_results, passed_df, quarantine_df


@task(name="load-to-neon-task", log_prints=True)
def load_to_neon_task(df: pd.DataFrame, batch_id: str):
    logger = get_run_logger()

    if df.empty:
        logger.info(f"No passed rows available for NeonDB load for {batch_id}")
        return 0

    pg_handler = PostgreSQLHandler(Config.NEON_DB_URL)
    pg_handler.insert_dataframe(df, table_name=Config.NEON_TABLE_NAME)

    logger.info(f"Loaded {len(df)} passed rows to NeonDB for {batch_id}")
    return len(df)
