"""Prefect tasks: raw and processed PostgreSQL loads."""
import pandas as pd
from prefect import task
from prefect.logging import get_run_logger

from config import Config
from storage.postgresql_handler import PostgreSQLHandler
from orchestrarion.tasks.quarantine_task import save_quarantine_to_mongo_task


@task(name="load-raw-to-neon-task", log_prints=True)
def load_raw_to_neon_task(df: pd.DataFrame, batch_id: str):
    logger = get_run_logger()

    if df.empty:
        logger.info(f"No raw rows available for NeonDB raw load for {batch_id}")
        return 0

    pg_handler = PostgreSQLHandler(Config.NEON_DB_URL)
    rows = pg_handler.insert_raw(df, table_name=Config.NEON_PROCESSED_TABLE)

    logger.info(f"Loaded {rows} raw rows to NeonDB raw table for {batch_id}")
    return rows


@task(name="load-processed-to-neon-task", log_prints=True)
def load_processed_to_neon_task(df: pd.DataFrame, batch_id: str):
    logger = get_run_logger()

    if df.empty:
        logger.info(f"No processed rows available for NeonDB processed load for {batch_id}")
        return {"demo": 0, "diag": 0, "vitals": 0, "quarantine": 0}

    pg_handler = PostgreSQLHandler(Config.NEON_DB_URL)
    demo_rows, diag_rows, vitals_rows, quarantine_df = pg_handler.insert_processed(
        df,
        demo_table=Config.NEON_DEMOGRAPHICS_TABLE,
        diag_table=Config.NEON_DIAGNOSIS_TABLE,
        vitals_table=Config.NEON_VITALS_TABLE,
    )

    if not quarantine_df.empty:
        save_quarantine_to_mongo_task(quarantine_df, batch_id)

    logger.info(
        f"Loaded processed rows to NeonDB for {batch_id} | "
        f"demo={demo_rows} | diag={diag_rows} | vitals={vitals_rows}"
    )
    return {"demo": demo_rows, "diag": diag_rows, "vitals": vitals_rows, "quarantine": len(quarantine_df)}
