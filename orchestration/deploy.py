import os
import subprocess
from datetime import timedelta
from dotenv import load_dotenv

from prefect.client.schemas.schedules import IntervalSchedule
from prefect.client.schemas.actions import WorkPoolCreate
from orchestration.flows.generate_flow import generate_and_publish
from orchestration.flows.process_flow import process_pipeline

load_dotenv()

PREFECT_API_URL   = os.getenv("PREFECT_API_URL", "http://localhost:4200/api")
WORK_POOL_NAME    = os.getenv("PREFECT_WORK_POOL", "process-pool")
GENERATE_INTERVAL = int(os.getenv("GENERATE_INTERVAL_SECONDS", "300"))
PROCESS_INTERVAL  = int(os.getenv("PROCESS_INTERVAL_SECONDS",  "300"))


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

    print("\n[1/2] Registering 'generate_and_publish' deployment...")
    generate_and_publish.from_source(
        source="/app",
        entrypoint="orchestration/flows/generate_flow.py:generate_and_publish",
    ).deploy(
        name="generate-and-publish",
        work_pool_name=WORK_POOL_NAME,
        schedule=IntervalSchedule(interval=timedelta(seconds=GENERATE_INTERVAL)),
        parameters={
            "batch_id":    None,
            "num_records": None,
            "topic":       None,
        },
        description="Generate synthetic healthcare data and publish to Kafka every 5 minutes.",
        tags=["generator", "kafka", "healthcare"],
        enforce_parameter_schema=False,
    )
    print(f"   OK — schedule: every {GENERATE_INTERVAL}s")

    print("\n[2/2] Registering 'process_pipeline' deployment...")
    process_pipeline.from_source(
        source="/app",
        entrypoint="orchestration/flows/process_flow.py:process_pipeline",
    ).deploy(
        name="process-pipeline",
        work_pool_name=WORK_POOL_NAME,
        schedule=IntervalSchedule(interval=timedelta(seconds=PROCESS_INTERVAL)),
        parameters={
            "topic":      None,
            "timeout_ms": 30000,
        },
        description="Consume from Kafka, run ETL, validate, and load to Neon every 5 minutes.",
        tags=["pipeline", "etl", "kafka", "neon"],
        enforce_parameter_schema=False,
    )
    print(f"   OK — schedule: every {PROCESS_INTERVAL}s")

    print("\nAll deployments registered successfully!")
    print(f"Prefect UI: {PREFECT_API_URL.replace('/api', '')}")


if __name__ == "__main__":
    register_deployments()