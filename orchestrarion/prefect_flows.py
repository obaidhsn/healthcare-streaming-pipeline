import pandas as pd
from typing import Dict, Any, List

from prefect import flow
from prefect.logging import get_run_logger

from orchestrarion.prefect_tasks import (
    generate_data_task,
    load_to_neon_task,
    transform_data_task,
    validate_after_task,
    validate_before_task,
)


# ----------------------------
# Helper: Build DataFrame
# ----------------------------
def build_dataframe(batch: Dict[str, Any]) -> pd.DataFrame:
    return pd.DataFrame(batch.get("records", []))


# ----------------------------
# Generate Data Flow
# ----------------------------
@flow(name="generate-data-flow", log_prints=True)
def generate_data_flow(num_batches: int = 1) -> List[str]:
    logger = get_run_logger()
    logger.info("Generate data flow started")

    batch_ids = generate_data_task(num_batches=num_batches)

    logger.info("Generate data flow completed | batches_generated=%s", len(batch_ids))
    return batch_ids


# ----------------------------
# Process Batch Flow
# ----------------------------
@flow(name="process-batch-flow", log_prints=True)
def process_batch_flow(batch: Dict[str, Any]) -> Dict[str, Any]:
    logger = get_run_logger()

    batch_id = batch.get("batch_id")
    df = build_dataframe(batch)

    logger.info("Processing batch %s | rows=%s", batch_id, len(df))

    try:
        # Step 1: Validate BEFORE
        validate_before_task(df, batch_id)

        # Step 2: Transform
        clean_df = transform_data_task(df, batch_id)

        # Step 3: Validate AFTER
        _, passed_df, quarantine_df = validate_after_task(clean_df, batch_id)

        # Step 4: Load
        loaded_rows = load_to_neon_task(passed_df, batch_id)

        result = {
            "batch_id": batch_id,
            "input_rows": len(df),
            "clean_rows": len(clean_df),
            "passed_rows": len(passed_df),
            "quarantined_rows": len(quarantine_df),
            "loaded_rows": loaded_rows,
        }

        logger.info(
            "Batch %s completed | input=%s clean=%s passed=%s quarantined=%s loaded=%s",
            batch_id,
            result["input_rows"],
            result["clean_rows"],
            result["passed_rows"],
            result["quarantined_rows"],
            result["loaded_rows"],
        )

        return result

    except Exception as exc:
        logger.exception("Batch %s failed: %s", batch_id, exc)

        return {
            "batch_id": batch_id,
            "status": "failed",
            "error": str(exc),
        }