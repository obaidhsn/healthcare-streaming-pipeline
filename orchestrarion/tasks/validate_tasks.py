"""Prefect tasks: before- and after-transformation validation."""
import pandas as pd
from prefect import task
from prefect.logging import get_run_logger

from validation.before import BeforeTransformationValidator
from validation.after import AfterTransformationValidator


@task(name="validate-before-task", log_prints=True)
def validate_before_task(df: pd.DataFrame, batch_id: str):
    logger = get_run_logger()
    validator = BeforeTransformationValidator()
    validation_results = validator.validate_and_save(df, batch_id)

    logger.info(f"Before-transformation validation completed for {batch_id}")
    return validation_results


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
