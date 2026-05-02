"""Prefect task: data transformation / cleaning."""
import pandas as pd
from prefect import task
from prefect.logging import get_run_logger

from transformations.transformations import clean_healthcare_data


@task(name="transform-data-task", log_prints=True)
def transform_data_task(df: pd.DataFrame, batch_id: str):
    logger = get_run_logger()
    clean_df = clean_healthcare_data(df)

    logger.info(f"Transformation completed for {batch_id} with {len(clean_df)} rows")
    return clean_df
