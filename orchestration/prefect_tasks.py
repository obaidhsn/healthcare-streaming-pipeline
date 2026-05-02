import json
import time
import uuid

import pandas as pd
import requests
from bson import ObjectId
from prefect import task
from prefect.logging import get_run_logger
from pymongo import MongoClient
from quixstreams import Application

from config import Config
from dataset_generator.python_synthetic_dataset import generate_batch
from ingestion_from_mongo.fetch_mongo_data import MongoBatchReader
from kafka_layer.kafka_producer import KafkaBatchProducer
from storage.postgresql_handler import PostgreSQLHandler
from transformations.transformations import clean_healthcare_data
from validation.validation_after_transformation import DataValidator as AfterTransformationValidator
from validation.validation_before_transformation import DataValidator as BeforeTransformationValidator


@task(name="generate-data-task", log_prints=True, retries=2, retry_delay_seconds=30)
def generate_data_task(num_batches: int = 1):
    logger = get_run_logger()
    generated_batch_ids = []

    logger.info(f"Starting data generation for {num_batches} batches")

    for _ in range(num_batches):
        response = requests.get(Config.DATA_API_URL, timeout=1200)
        response.raise_for_status()

        payload = response.json()

        if payload.get("status") != "success":
            raise RuntimeError(payload.get("message", "API request failed"))

        data = payload["data"]
        batch_id = data["batch_id"]
        generated_batch_ids.append(batch_id)

        logger.info(f"Batch {batch_id} generated and stored in MongoDB successfully")

    return generated_batch_ids


@task(name="generate-faker-data-task", log_prints=True)
def generate_faker_data_task(num_batches: int = 1):
    logger = get_run_logger()
    producer = KafkaBatchProducer()
    generated_batch_ids = []

    logger.info(f"Starting faker data generation for {num_batches} batches")

    for _ in range(num_batches):
        data = generate_batch()
        batch_id = data["batch_id"]
        generated_batch_ids.append(batch_id)

        producer.publish_batch(data)

        logger.info(f"Faker batch {batch_id} published to Kafka successfully")

    return generated_batch_ids


@task(name="validate-before-task", log_prints=True)
def validate_before_task(df: pd.DataFrame, batch_id: str):
    logger = get_run_logger()
    validator = BeforeTransformationValidator()
    validation_results = validator.validate_and_save(df, batch_id)

    logger.info(f"Before-transformation validation completed for {batch_id}")
    return validation_results


@task(name="transform-data-task", log_prints=True)
def transform_data_task(df: pd.DataFrame, batch_id: str):
    logger = get_run_logger()
    clean_df = clean_healthcare_data(df)

    logger.info(f"Transformation completed for {batch_id} with {len(clean_df)} rows")
    return clean_df


@task(name="validate-after-task", log_prints=True)
def validate_after_task(df: pd.DataFrame, batch_id: str):
    logger = get_run_logger()
    validator = AfterTransformationValidator()
    validation_results, passed_df, quarantine_df = validator.validate_and_save(df, batch_id)

    logger.info(
        f"After-transformation validation completed for {batch_id} | "
        f"passed_rows={len(passed_df)} | quarantined_rows={len(quarantine_df)}"
    )
    return validation_results, passed_df, quarantine_df


@task(name="load-to-neon-task", log_prints=True)
def load_to_neon_task(df: pd.DataFrame, batch_id: str):
    logger = get_run_logger()

    if df.empty:
        logger.info(f"No passed rows available for NeonDB load for {batch_id}")
        return 0

    pg_handler = PostgreSQLHandler(Config.NEON_DB_URL)
    pg_handler.insert_dataframe(df, table_name=Config.NEON_TABLE_NAME)

    logger.info(f"Loaded {len(df)} passed rows to NeonDB for {batch_id}")
    return len(df)


@task(name="consume-kafka-to-mongo-task", log_prints=True, retries=1, retry_delay_seconds=30)
def consume_kafka_to_mongo_task(max_poll_time: float = 60.0, max_batches: int = 10):
    logger = get_run_logger()
    consumed_batch_ids = []

    if not Config.MONGODB_URI:
        raise RuntimeError("MONGODB_URI is missing in .env")

    # Unique consumer group per run so auto_offset_reset="earliest" always reads from the beginning
    consumer_group = f"{Config.KAFKA_CONSUMER_GROUP}-{uuid.uuid4().hex[:6]}"

    app = Application(
        broker_address=Config.KAFKA_BROKER,
        consumer_group=consumer_group,
        auto_offset_reset="earliest",
        loglevel=Config.KAFKA_LOG_LEVEL,
    )

    mongo_client = MongoClient(Config.MONGODB_URI)
    mongo_db = mongo_client[Config.MONGODB_DB_NAME]
    mongo_collection = mongo_db[Config.MONGODB_COLLECTION]

    logger.info(
        f"Starting Kafka consumer | broker={Config.KAFKA_BROKER} "
        f"| topic={Config.KAFKA_TOPIC_RAW_BATCHES} | group={consumer_group} "
        f"| max_poll_time={max_poll_time}s | max_batches={max_batches}"
    )

    with app.get_consumer(auto_commit_enable=False) as consumer:
        consumer.subscribe(topics=[Config.KAFKA_TOPIC_RAW_BATCHES])

        start_time = time.time()
        while len(consumed_batch_ids) < max_batches and (time.time() - start_time) < max_poll_time:
            remaining_time = max_poll_time - (time.time() - start_time)
            if remaining_time <= 0:
                break

            msg = consumer.poll(timeout=min(1.0, remaining_time))

            if msg is None:
                continue

            if msg.error():
                logger.error("Kafka consumer error: %s", msg.error())
                continue

            try:
                raw_value = msg.value()
                if isinstance(raw_value, bytes):
                    decoded_value = raw_value.decode("utf-8", errors="replace")
                else:
                    decoded_value = str(raw_value)

                event = json.loads(decoded_value)
                payload = event.get("payload", {})
                batch_id = payload.get("batch_id")

                if not batch_id:
                    logger.warning("Message missing batch_id, skipping")
                    continue

                # Idempotency: skip if already in MongoDB
                if mongo_collection.find_one({"batch_id": batch_id}):
                    logger.info("Batch %s already in MongoDB, skipping", batch_id)
                    consumer.store_offsets(message=msg)
                    continue

                document = {
                    "batch_id": batch_id,
                    "records": payload.get("records", []),
                    "stored_at": event.get("timestamp"),
                    "source": event.get("source"),
                    "type": event.get("type"),
                    "status": "pending",
                }

                mongo_collection.insert_one(document)
                consumed_batch_ids.append(batch_id)
                consumer.store_offsets(message=msg)

                logger.info("Batch %s consumed from Kafka and stored in MongoDB", batch_id)

            except Exception as exc:
                logger.exception("Error processing Kafka message: %s", exc)

    mongo_client.close()
    logger.info(
        f"Kafka consumer completed | batches_consumed={len(consumed_batch_ids)} | duration={time.time() - start_time:.1f}s"
    )
    return consumed_batch_ids


@task(name="fetch-batches-from-mongo-task", log_prints=True)
def fetch_batches_from_mongo_task(batch_ids: list):
    logger = get_run_logger()
    if not batch_ids:
        logger.info("No batch IDs provided, skipping MongoDB fetch")
        return []

    reader = MongoBatchReader()
    batches = reader.fetch_batches_by_ids(batch_ids)
    reader.client.close()

    logger.info(f"Fetched {len(batches)} batches from MongoDB for IDs: {batch_ids}")
    return batches


@task(name="fetch-unprocessed-batches-from-mongo-task", log_prints=True)
def fetch_unprocessed_batches_from_mongo_task(max_batches: int = 10):
    logger = get_run_logger()

    if not Config.MONGODB_URI:
        raise RuntimeError("MONGODB_URI is missing in .env")

    mongo_client = MongoClient(Config.MONGODB_URI)
    mongo_db = mongo_client[Config.MONGODB_DB_NAME]
    mongo_collection = mongo_db[Config.MONGODB_COLLECTION]

    cursor = (
        mongo_collection.find({"status": {"$in": ["pending", None]}})
        .sort("stored_at", 1)
        .limit(max_batches)
    )

    batches = []
    for document in cursor:
        batch_id = document.get("batch_id")
        if not batch_id:
            continue

        mongo_collection.update_one(
            {"_id": document["_id"]},
            {"$set": {"status": "processing"}}
        )

        batches.append({
            "mongo_id": str(document["_id"]),
            "batch_id": batch_id,
            "records": document.get("records", []),
            "stored_at": document.get("stored_at"),
        })

    mongo_client.close()
    logger.info(f"Fetched {len(batches)} unprocessed batches from MongoDB")
    return batches


@task(name="mark-batch-processed-task", log_prints=True)
def mark_batch_processed_task(mongo_id: str):
    logger = get_run_logger()

    if not Config.MONGODB_URI:
        raise RuntimeError("MONGODB_URI is missing in .env")

    mongo_client = MongoClient(Config.MONGODB_URI)
    mongo_db = mongo_client[Config.MONGODB_DB_NAME]
    mongo_collection = mongo_db[Config.MONGODB_COLLECTION]

    result = mongo_collection.update_one(
        {"_id": ObjectId(mongo_id)},
        {"$set": {"status": "processed"}}
    )

    mongo_client.close()
    if result.modified_count:
        logger.info(f"Marked batch {mongo_id} as processed in MongoDB")
    else:
        logger.warning(f"Batch {mongo_id} not found or already processed")
    return result.modified_count
