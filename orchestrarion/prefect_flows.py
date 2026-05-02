import pandas as pd
from prefect import flow
from prefect.logging import get_run_logger

from orchestrarion.tasks.generate_data_task import generate_data_task
from orchestrarion.tasks.validate_tasks import validate_after_task, validate_before_task
from orchestrarion.tasks.transform_task import transform_data_task
from orchestrarion.tasks.quarantine_task import save_quarantine_to_mongo_task
from orchestrarion.tasks.storage_tasks import load_processed_to_neon_task, load_raw_to_neon_task


@flow(name="generate-data-flow", log_prints=True)
def generate_data_flow(num_batches: int = 1):
    logger = get_run_logger()
    logger.info("Generate data flow started")

    generated_batch_ids = generate_data_task(num_batches=num_batches)

    logger.info(
        f"Generate data flow completed | batches_generated={len(generated_batch_ids)}"
    )
    return generated_batch_ids


@flow(name="process-batch-flow", log_prints=True)
def process_batch_flow(batch: dict):
    logger = get_run_logger()

    batch_id = batch["batch_id"]
    raw_df = pd.DataFrame(batch["records"])

    logger.info(f"Process batch flow started for {batch_id} with {len(raw_df)} rows")

    before_results = validate_before_task(raw_df, batch_id)
    clean_df = transform_data_task(raw_df, batch_id)
    after_results, passed_df, quarantine_df = validate_after_task(clean_df, batch_id)

    save_quarantine_to_mongo_task(quarantine_df, batch_id)
    raw_rows = load_raw_to_neon_task(passed_df, batch_id)
    processed_result = load_processed_to_neon_task(passed_df, batch_id)

    before_failed = int((~before_results["success"]).sum()) if "success" in before_results.columns else 0
    before_critical_failed = int(
        ((~before_results["success"]) & (before_results.get("severity") == "critical")).sum()
    ) if "success" in before_results.columns else 0
    after_failed = int((~after_results["success"]).sum()) if "success" in after_results.columns else 0

    logger.info(
        f"Process batch flow completed for {batch_id} | "
        f"before_failed_checks={before_failed} | "
        f"before_critical_failed={before_critical_failed} | "
        f"after_failed_checks={after_failed} | "
        f"clean_rows={len(clean_df)} | "
        f"passed_rows={len(passed_df)} | "
        f"quarantined_rows={len(quarantine_df)} | "
        f"raw_loaded={raw_rows} | "
        f"processed_demo={processed_result['demo']} | "
        f"processed_diag={processed_result['diag']} | "
        f"processed_vitals={processed_result['vitals']}"
    )

    return {
        "batch_id": batch_id,
        "before_failed_checks": before_failed,
        "before_critical_failed": before_critical_failed,
        "after_failed_checks": after_failed,
        "clean_rows": len(clean_df),
        "passed_rows": len(passed_df),
        "quarantined_rows": len(quarantine_df),
        "raw_loaded": raw_rows,
        "processed": processed_result,
    }
