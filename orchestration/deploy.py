"""
Prefect deployment registration script (Prefect 3.x).

Registers both flows as deployments with interval-based schedules.
Run this once after the Prefect server is running:

    python orchestration/deploy.py

Prerequisites:
    - Prefect server running (docker-compose up prefect-server)
    - PREFECT_API_URL env var pointing to the server
"""

import os
import asyncio
from dotenv import load_dotenv

from prefect.client.schemas.schedules import IntervalSchedule

from orchestration.flows.generate_flow import generate_and_publish
from orchestration.flows.process_flow import process_pipeline

load_dotenv()

PREFECT_API_URL = os.getenv("PREFECT_API_URL", "http://localhost:4200/api")
WORK_POOL_NAME = os.getenv("PREFECT_WORK_POOL", "docker-pool")

# Schedule intervals (seconds)
GENERATE_INTERVAL = int(os.getenv("GENERATE_INTERVAL_SECONDS", "300"))      # 5 min
PROCESS_INTERVAL = int(os.getenv("PROCESS_INTERVAL_SECONDS", "300"))        # 5 min


def ensure_work_pool():
    """Create the work pool if it doesn't already exist."""
    import subprocess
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
        print("WARNING: prefect CLI not found. Make sure Prefect is installed.")


def register_deployments():
    """Register both flows as Prefect deployments with schedules."""

    print(f"Connecting to Prefect server at: {PREFECT_API_URL}")
    os.environ["PREFECT_API_URL"] = PREFECT_API_URL

    ensure_work_pool()

    # -------------------------------
    # Flow 1: generate_and_publish
    # -------------------------------
    print("\n[1/2] Registering 'generate_and_publish' deployment...")
    generate_and_publish.deploy(
        name="generate-and-publish",
        work_pool_name=WORK_POOL_NAME,
        schedule=IntervalSchedule(
            interval=GENERATE_INTERVAL,
        ),
        image="python:3.11-slim",
        build=False,
        push=False,
        parameters={
            "batch_id": None,       # auto-generated with timestamp
            "num_records": None,    # uses generator default (10-20)
            "topic": None,          # uses env KAFKA_TOPIC
        },
        description="Generate synthetic healthcare data and publish to Kafka every 5 minutes.",
        tags=["generator", "kafka", "healthcare"],
        enforce_parameter_schema=False,
    )
    print(f"   OK — schedule: every {GENERATE_INTERVAL}s")

    # -------------------------------
    # Flow 2: process_pipeline
    # -------------------------------
    print("\n[2/2] Registering 'process_pipeline' deployment...")
    process_pipeline.deploy(
        name="process-pipeline",
        work_pool_name=WORK_POOL_NAME,
        schedule=IntervalSchedule(
            interval=PROCESS_INTERVAL,
        ),
        image="python:3.11-slim",
        build=False,
        push=False,
        parameters={
            "topic": None,          # uses env KAFKA_TOPIC
            "timeout_ms": 30000,
        },
        description="Consume from Kafka, run ETL, validate, and load to Neon every 5 minutes.",
        tags=["pipeline", "etl", "kafka", "neon"],
        enforce_parameter_schema=False,
    )
    print(f"   OK — schedule: every {PROCESS_INTERVAL}s")

    print("\nAll deployments registered successfully!")
    print(f"Prefect UI: {PREFECT_API_URL.replace('/api', '')}")
    print(f"Start workers with: prefect worker start -p {WORK_POOL_NAME}")


if __name__ == "__main__":
    register_deployments()
