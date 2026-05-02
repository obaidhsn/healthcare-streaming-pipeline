import os
import subprocess
from datetime import timedelta
from dotenv import load_dotenv

from prefect.client.schemas.schedules import IntervalSchedule

from orchestration.prefect_flows import consume_kafka_flow, generate_data_flow, process_batch_flow

load_dotenv()

PREFECT_API_URL = os.getenv("PREFECT_API_URL", "http://localhost:4200/api")
WORK_POOL_NAME = os.getenv("PREFECT_WORK_POOL", "docker-pool")
GENERATE_INTERVAL = int(os.getenv("GENERATE_INTERVAL_SECONDS", "300"))
PROCESS_INTERVAL = int(os.getenv("PROCESS_INTERVAL_SECONDS", "300"))
CONSUME_INTERVAL = int(os.getenv("CONSUME_INTERVAL_SECONDS", "300"))


def ensure_work_pool():
    try:
        result = subprocess.run(
            ["prefect", "work-pool", "create", WORK_POOL_NAME, "--type", "process"],
            capture_output=True,
            text=True,
        )
        if result.returncode == 0 or "already exists" in result.stderr.lower():
            print(f"Work pool '{WORK_POOL_NAME}' ready")
        else:
            print(f"Work pool check: {result.stderr.strip()}")
    except FileNotFoundError:
        print("WARNING: prefect CLI not found.")


def register_deployments():
    print(f"Connecting to Prefect server at: {PREFECT_API_URL}")
    os.environ["PREFECT_API_URL"] = PREFECT_API_URL

    ensure_work_pool()

    print("\n[1/3] Registering 'generate_data_flow' deployment...")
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

    print("\n[2/3] Registering 'consume_kafka_flow' deployment...")
    consume_kafka_flow.from_source(
        source="/app",
        entrypoint="orchestration/prefect_flows.py:consume_kafka_flow",
    ).deploy(
        name="consume-kafka-deployment",
        work_pool_name=WORK_POOL_NAME,
        schedule=IntervalSchedule(interval=timedelta(seconds=CONSUME_INTERVAL)),
        parameters={"max_poll_time": 60.0, "max_batches": 10},
        description="Consume raw batches from Kafka, store in MongoDB, then run ETL, validate, and load to Neon every 5 minutes.",
        tags=["consumer", "kafka", "mongo", "pipeline", "etl", "neon"],
        enforce_parameter_schema=False,
    )
    print(f"   OK — schedule: every {CONSUME_INTERVAL}s")

    print("\n[3/3] Registering 'process_batch_flow' deployment...")
    process_batch_flow.from_source(
        source="/app",
        entrypoint="orchestration/prefect_flows.py:process_batch_flow",
    ).deploy(
        name="process-batch-deployment",
        work_pool_name=WORK_POOL_NAME,
        schedule=IntervalSchedule(interval=timedelta(seconds=PROCESS_INTERVAL)),
        parameters={},
        description="Manual/ad-hoc batch processing: Run ETL, validate, and load to Neon. (Scheduled pipeline now handled by consume-kafka-deployment)",
        tags=["pipeline", "etl", "neon"],
        enforce_parameter_schema=False,
    )
    print(f"   OK — schedule: every {PROCESS_INTERVAL}s")

    print("\nAll deployments registered successfully!")
    print(f"Prefect UI: {PREFECT_API_URL.replace('/api', '')}")


if __name__ == "__main__":
    register_deployments()
