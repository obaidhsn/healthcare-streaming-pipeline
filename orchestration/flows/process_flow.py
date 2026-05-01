"""
Prefect Flow 2: Run ETL, validate, and load to Neon.

Schedule: Runs at regular intervals (e.g., every 5 minutes, offset from Flow 1).
Each stage independently consumes from its Kafka input topic and publishes to
its output topic. Data flows: healthcare_raw → healthcare_clean → healthcare_validated → Neon.
"""

from prefect import flow, task, get_run_logger

from transformations.transformations import clean_healthcare_data
from validation.validation import validate_data
from storage.loader import load_to_neon


@task(retries=2, retry_delay_seconds=15)
def transform_data_task() -> str:
    """
    Clean and transform raw data from Kafka (healthcare_raw) and publish to healthcare_clean.

    Returns
    -------
    str
        Batch identifier of the processed batch.
    """
    logger = get_run_logger()
    logger.info("Transforming data from Kafka (healthcare_raw → healthcare_clean)")

    cleaned_batch = clean_healthcare_data()
    if cleaned_batch is None:
        raise RuntimeError("Failed to transform data")

    batch_id = cleaned_batch.get("batch_id", "unknown")
    logger.info(f"Cleaned data for {batch_id}: {len(cleaned_batch.get('records', []))} rows after cleaning")

    return batch_id


@task(retries=2, retry_delay_seconds=15)
def validate_data_task() -> dict:
    """
    Run Great Expectations validation on cleaned data from Kafka (healthcare_clean)
    and publish to healthcare_validated (only if all checks pass).

    Returns
    -------
    dict
        Validation report summary {"passed": bool, "checks": list}.
    """
    logger = get_run_logger()
    logger.info("Validating data from Kafka (healthcare_clean → healthcare_validated)")

    report_df = validate_data()
    if report_df is None:
        raise RuntimeError("Failed to validate data")

    passed = report_df["passed"].all()
    failed_checks = report_df[~report_df["passed"]]["check"].tolist()

    logger.info(f"Validation: {'PASSED' if passed else 'FAILED'}")
    if failed_checks:
        logger.warning(f"Failed checks: {failed_checks}")

    return {
        "passed": bool(passed),
        "checks": report_df.to_dict("records"),
    }


@task(retries=2, retry_delay_seconds=15)
def load_to_neon_task(validation_result: dict) -> str:
    """
    Load validated data from Kafka (healthcare_validated) to Neon PostgreSQL.

    Parameters
    ----------
    validation_result : dict
        Result from validate_data_task. Must have "passed" key.

    Returns
    -------
    str
        Status message ("loaded" or "skipped").
    """
    logger = get_run_logger()

    if not validation_result.get("passed", False):
        logger.warning("Batch failed validation. Skipping load.")
        return "skipped"

    logger.info("Loading validated data to Neon from Kafka (healthcare_validated)")
    load_to_neon()
    logger.info("Data loaded to Neon successfully")

    return "loaded"


@flow(name="process_pipeline", log_prints=True)
def process_pipeline():
    """
    Prefect flow: transform, validate, and load to Neon.

    Each task independently consumes from its designated Kafka input topic
    and publishes to its output topic. This prevents double-consumption and
    keeps the pipeline decoupled.

    Data flow:
      healthcare_raw → transform_data_task → healthcare_clean
      healthcare_clean → validate_data_task → healthcare_validated
      healthcare_validated → load_to_neon_task → Neon PostgreSQL
    """
    logger = get_run_logger()
    logger.info("=== Flow 2: process_pipeline started ===")

    # 1. Transform / Clean (consumes from healthcare_raw, publishes to healthcare_clean)
    batch_id = transform_data_task()

    # 2. Validate (consumes from healthcare_clean, publishes to healthcare_validated)
    validation_result = validate_data_task()

    # 3. Load to Neon (consumes from healthcare_validated, conditional on validation)
    load_status = load_to_neon_task(validation_result=validation_result)

    logger.info(f"=== Flow 2 completed for {batch_id} ===")

    return {"batch_id": batch_id, "validation": validation_result, "load_status": load_status}


if __name__ == "__main__":
    process_pipeline()
