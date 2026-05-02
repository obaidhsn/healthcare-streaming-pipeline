import os
import time
from datetime import timedelta
from dotenv import load_dotenv

from prefect.client.schemas.schedules import IntervalSchedule
from prefect import get_client
from prefect.client.schemas.actions import WorkPoolCreate
from prefect.exceptions import ObjectNotFound

from orchestration.prefect_flows import (
    consume_kafka_flow,
    generate_data_flow,
    process_batch_flow,
    process_mongo_batches_flow,
)

load_dotenv()

PREFECT_API_URL = os.getenv("PREFECT_API_URL", "http://localhost:4200/api")
WORK_POOL_NAME = os.getenv("PREFECT_WORK_POOL", "docker-pool")
GENERATE_INTERVAL = int(os.getenv("GENERATE_INTERVAL_SECONDS", "300"))
PROCESS_INTERVAL = int(os.getenv("PROCESS_INTERVAL_SECONDS", "300"))
CONSUME_INTERVAL = int(os.getenv("CONSUME_INTERVAL_SECONDS", "300"))


def ensure_work_pool(max_retries=10, delay=5):
    print(f"Ensuring work pool '{WORK_POOL_NAME}' exists...")
    for attempt in range(1, max_retries + 1):
        try:
            with get_client(sync_client=True) as client:
                try:
                    client.read_work_pool(WORK_POOL_NAME)
                    print(f"Work pool '{WORK_POOL_NAME}' already exists.")
                    return
                except ObjectNotFound:
                    client.create_work_pool(
                        WorkPoolCreate(name=WORK_POOL_NAME, type="process")
                    )
                    print(f"Work pool '{WORK_POOL_NAME}' created successfully.")
                    return
        except Exception as exc:
            print(f"  Attempt {attempt}/{max_retries}: {exc}")
            if attempt < max_retries:
                time.sleep(delay)
            else:
                raise RuntimeError(
                    f"Failed to create work pool '{WORK_POOL_NAME}' after {max_retries} attempts."
                ) from exc


def register_deployments():
    print(f"Connecting to Prefect server at: {PREFECT_API_URL}")
    os.environ["PREFECT_API_URL"] = PREFECT_API_URL

    ensure_work_pool()

    print("\n[1/4] Registering 'generate_data_flow' deployment...")
    generate_data_flow.from_source(
        source="/app",
        entrypoint="orchestration/prefect_flows.py:generate_data_flow",
    ).deploy(
        name="generate-data-deployment",
        work_pool_name=WORK_POOL_NAME,
        schedule=IntervalSchedule(interval=timedelta(seconds=GENERATE_INTERVAL)),
        parameters={"num_batches": 1},
        description="Generate synthetic healthcare data and publish to Kafka every 5 minutes.",
        tags=["generator", "kafka", "healthcare"],
        enforce_parameter_schema=False,
    )
    print(f"   OK — schedule: every {GENERATE_INTERVAL}s")

    print("\n[2/4] Registering 'consume_kafka_flow' deployment...")
    consume_kafka_flow.from_source(
        source="/app",
        entrypoint="orchestration/prefect_flows.py:consume_kafka_flow",
    ).deploy(
        name="consume-kafka-deployment",
        work_pool_name=WORK_POOL_NAME,
        schedule=IntervalSchedule(interval=timedelta(seconds=CONSUME_INTERVAL)),
        parameters={"max_poll_time": 60.0, "max_batches": 10},
        description="Consume raw batches from Kafka and store in MongoDB every 5 minutes.",
        tags=["consumer", "kafka", "mongo"],
        enforce_parameter_schema=False,
    )
    print(f"   OK — schedule: every {CONSUME_INTERVAL}s")

    print("\n[3/4] Registering 'process_mongo_batches_flow' deployment...")
    process_mongo_batches_flow.from_source(
        source="/app",
        entrypoint="orchestration/prefect_flows.py:process_mongo_batches_flow",
    ).deploy(
        name="process-mongo-batches-deployment",
        work_pool_name=WORK_POOL_NAME,
        schedule=IntervalSchedule(interval=timedelta(seconds=PROCESS_INTERVAL)),
        parameters={"max_batches": 10},
        description="Fetch unprocessed batches from MongoDB, run ETL, validate, and load to Neon every 5 minutes.",
        tags=["pipeline", "etl", "neon", "mongo"],
        enforce_parameter_schema=False,
    )
    print(f"   OK — schedule: every {PROCESS_INTERVAL}s")

    # print("\n[4/4] Registering 'process_batch_flow' deployment (manual/ad-hoc only)...")
    # process_batch_flow.from_source(
    #     source="/app",
    #     entrypoint="orchestration/prefect_flows.py:process_batch_flow",
    # ).deploy(
    #     name="process-batch-deployment",
    #     work_pool_name=WORK_POOL_NAME,
    #     parameters={},
    #     description="Manual/ad-hoc batch processing: Run ETL, validate, and load to Neon. Trigger with a batch dict parameter.",
    #     tags=["pipeline", "etl", "neon"],
    #     enforce_parameter_schema=False,
    # )
    # print(f"   OK — no schedule (manual trigger only)")

    # print("\nAll deployments registered successfully!")
    # print(f"Prefect UI: {PREFECT_API_URL.replace('/api', '')}")


if __name__ == "__main__":
    register_deployments()
