import time

from config import Config
from ingestion_from_mongo.fetch_mongo_data import MongoBatchReader
from orchestrarion.prefect_flows import generate_data_flow, process_batch_flow
from storage.postgresql_handler import PostgreSQLHandler


NUM_BATCHES_PER_CYCLE = 1
GENERATION_INTERVAL_SECONDS = 5
GENERATION_ERROR_WAIT_SECONDS = 10


def backfill_unprocessed_batches(reader: MongoBatchReader) -> int:
    """Find batches in MongoDB not yet in PostgreSQL and process them."""
    print("Checking for unprocessed batches in MongoDB...")

    mongo_batch_ids = reader.get_all_batch_ids()
    if not mongo_batch_ids:
        print("No batches found in MongoDB.")
        return 0

    pg_handler = PostgreSQLHandler(Config.NEON_DB_URL)
    pg_batch_ids = pg_handler.get_existing_batch_ids(Config.NEON_PROCESSED_TABLE)

    unprocessed = mongo_batch_ids - pg_batch_ids
    if not unprocessed:
        print(f"All {len(mongo_batch_ids)} batches are already in PostgreSQL.")
        return 0

    print(f"Found {len(unprocessed)} unprocessed batch(s): {sorted(unprocessed)}")

    batches = reader.fetch_batches_by_ids(list(unprocessed))
    processed_count = 0
    for batch in batches:
        batch_id = batch["batch_id"]
        try:
            print(f"Backfilling batch {batch_id} ({len(batch.get('records', []))} records)")
            process_batch_flow(batch)
            processed_count += 1
            print(f"Batch {batch_id}: backfill complete.")
        except Exception as exc:
            print(f"Batch {batch_id}: backfill FAILED — {exc}")

    print(f"Backfill finished. Processed {processed_count}/{len(unprocessed)} missing batches.")
    return processed_count


def run_pipeline(
    num_batches=NUM_BATCHES_PER_CYCLE,
    sleep_seconds=GENERATION_INTERVAL_SECONDS,
    error_wait_seconds=GENERATION_ERROR_WAIT_SECONDS,
):
    """
    Main pipeline loop.
    1. On startup: backfill any batches in MongoDB not yet in PostgreSQL.
    2. Calls the data generator API to produce batches (published to Kafka).
    3. Polls MongoDB for newly arrived batches.
    4. Validates, transforms, and loads clean data into PostgreSQL.
    """
    reader = MongoBatchReader()

    # Process any leftover / missed batches before starting the live loop
    backfill_unprocessed_batches(reader)

    # while True:
    #     try:
    #         batch_ids = generate_data_flow(num_batches=num_batches)
    #         print(f"Generated batches: {batch_ids}")

    #         for batch in reader.iterate_batches(wait_for_new=True, poll_interval=3):
    #             batch_id = batch["batch_id"]
    #             if batch_ids and batch_id not in batch_ids:
    #                 continue

    #             print(f"Batch {batch_id}: fetched from MongoDB, starting processing.")
    #             process_batch_flow(batch)
    #             print(f"Batch {batch_id}: processing complete.")

    #             if batch_ids and batch_id in batch_ids:
    #                 batch_ids.remove(batch_id)
    #                 if not batch_ids:
    #                     break

    #         print(f"Waiting {sleep_seconds} seconds before next cycle.")
    #         time.sleep(sleep_seconds)

    #     except Exception as e:
    #         print(f"Pipeline Error: {e}")
    #         print(f"Waiting {error_wait_seconds} seconds before retry.")
    #         time.sleep(error_wait_seconds)


if __name__ == "__main__":
    print("Starting pipeline...")
    print("Ensure the Data Generator API and Kafka Consumer are running in separate terminals.")
    run_pipeline()
