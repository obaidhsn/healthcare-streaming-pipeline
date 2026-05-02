import pandas as pd
from prefect import flow
from prefect.logging import get_run_logger

from config import Config
from orchestration.prefect_tasks import (
    consume_kafka_to_mongo_task,
    fetch_batches_from_mongo_task,
    generate_data_task,
    generate_faker_data_task,
    load_to_neon_task,
    transform_data_task,
    validate_after_task,
    validate_before_task,
)


@flow(name="generate-data-flow", log_prints=True)
def generate_data_flow(num_batches: int = 1):
    logger = get_run_logger()
    mode = Config.DATA_GENERATION_MODE
    logger.info(f"Generate data flow started | mode={mode}")

    if mode == "faker":
        generated_batch_ids = generate_faker_data_task(num_batches=num_batches)
    else:
        generated_batch_ids = generate_data_task(num_batches=num_batches)

    logger.info(
        f"Generate data flow completed | mode={mode} | batches_generated={len(generated_batch_ids)}"
    )
    return generated_batch_ids


@flow(name="process-batch-flow", log_prints=True)
def process_batch_flow(batch: dict):
    logger = get_run_logger()

    batch_id = batch["batch_id"]
    df = pd.DataFrame(batch["records"])

    logger.info(f"Process batch flow started for {batch_id} with {len(df)} rows")

    validate_before_task(df, batch_id)
    clean_df = transform_data_task(df, batch_id)
    _, passed_df, quarantine_df = validate_after_task(clean_df, batch_id)
    loaded_rows = load_to_neon_task(passed_df, batch_id)

    logger.info(
        f"Process batch flow completed for {batch_id} | "
        f"clean_rows={len(clean_df)} | "
        f"passed_rows={len(passed_df)} | "
        f"quarantined_rows={len(quarantine_df)} | "
        f"loaded_rows={loaded_rows}"
    )

    return {
        "batch_id": batch_id,
        "clean_rows": len(clean_df),
        "passed_rows": len(passed_df),
        "quarantined_rows": len(quarantine_df),
        "loaded_rows": loaded_rows,
    }


@flow(name="consume-kafka-flow", log_prints=True)
def consume_kafka_flow(max_poll_time: float = 60.0, max_batches: int = 10):
    logger = get_run_logger()
    logger.info(f"Consume Kafka flow started | max_poll_time={max_poll_time}s | max_batches={max_batches}")

    consumed_batch_ids = consume_kafka_to_mongo_task(max_poll_time=max_poll_time, max_batches=max_batches)

    logger.info(
        f"Consume Kafka flow completed | batches_consumed={len(consumed_batch_ids)}"
    )
    return {"consumed": len(consumed_batch_ids)}


@flow(name="process-mongo-batches-flow", log_prints=True)
def process_mongo_batches_flow(max_batches: int = 10):
    from orchestration.prefect_tasks import (
        fetch_unprocessed_batches_from_mongo_task,
        mark_batch_processed_task,
    )

    logger = get_run_logger()
    logger.info(f"Process MongoDB batches flow started | max_batches={max_batches}")

    batches = fetch_unprocessed_batches_from_mongo_task(max_batches=max_batches)

    if not batches:
        logger.info("No unprocessed batches found in MongoDB, skipping pipeline")
        return {"processed": 0}

    processed_count = 0
    for batch in batches:
        try:
            result = process_batch_flow(batch)
            if result:
                mark_batch_processed_task(batch["mongo_id"])
                processed_count += 1
        except Exception as exc:
            logger.error(f"Failed to process batch {batch.get('batch_id')}: {exc}")

    logger.info(
        f"Process MongoDB batches flow completed | batches_processed={processed_count}"
    )
    return {"processed": processed_count}
