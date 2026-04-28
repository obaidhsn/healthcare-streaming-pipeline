# DE-Project-Group1

End-to-end healthcare data engineering pipeline with:

- synthetic healthcare batch generation
- Apache Kafka for raw stream transport
- MongoDB as raw landing storage
- transformation and validation with Great Expectations
- quarantine handling for bad rows
- loading passed rows into Neon PostgreSQL
- FastAPI analytics backend
- Streamlit analytics frontend
- Prefect flows and task logging for processing

## Pipeline Overview

The current full architecture is:

1. Generate a healthcare batch through the generator API.
2. Publish that batch to Kafka.
3. Consume the Kafka message and store the batch in MongoDB.
4. Read raw batches from MongoDB.
5. Run before-transformation validation and save the summary report.
6. Transform and normalize the batch.
7. Run after-transformation validation.
8. Quarantine bad rows batch-wise.
9. Load only passed rows into NeonDB.
10. Fetch analytics from NeonDB through FastAPI.
11. Show analytics in Streamlit.

In short:

```text
Generator API -> Kafka -> MongoDB -> Prefect Processing -> NeonDB -> FastAPI -> Streamlit
```

## Project Structure

```text
backend/                 FastAPI analytics backend
dataset_generator/       Prompt, generator client, API
frontend/                Streamlit analytics dashboard
ingestion_from_mongo/    MongoDB batch reader
kafka_layer/             Kafka producer and consumer
orchestrarion/           Prefect tasks and flows
storage/                 Neon/PostgreSQL loader
transformations/         Cleaning and imputation logic
validation/              Before/after validation, summaries, quarantine
config.py                Environment-driven configuration
pipeline.py              Main runner
```

## Main Components

### 1. Data Generation

- `dataset_generator/api.py`
  - exposes the data generation endpoint
  - generates healthcare data
  - publishes generated batches to Kafka
- `dataset_generator/dataset_generator_client.py`
  - tries Gemini first
  - falls back to Ollama if Gemini fails

### 2. Kafka Layer

- `kafka_layer/kafka_producer.py`
  - wraps one generated batch into a Kafka event
  - publishes one Kafka message per batch
- `kafka_layer/kafka_consumer_to_mongo.py`
  - consumes Kafka messages
  - writes batches into MongoDB

### 3. Processing Pipeline

- `ingestion_from_mongo/fetch_mongo_data.py`
  - reads raw batches from MongoDB
- `validation/validation_before_transformation.py`
  - Great Expectations summary only
  - no row quarantine
- `transformations/transformations.py`
  - normalizes and imputes values
- `validation/validation_after_transformation.py`
  - Great Expectations summary
  - row-level quarantine
  - only passed rows move forward
- `storage/postgresql_handler.py`
  - appends passed rows into NeonDB

### 4. Analytics Layer

- `backend/backend.py`
  - reads latest records from NeonDB
  - creates analytics payloads
- `frontend/frontend.py`
  - calls backend
  - renders dashboard
  - auto-refreshes every 5 minutes

### 5. Prefect

- `orchestrarion/prefect_tasks.py`
  - task wrappers for generation, validation, transformation, and Neon load
- `orchestrarion/prefect_flows.py`
  - `generate_data_flow`
  - `process_batch_flow`

Prefect is used for:

- flow execution
- task-level logging
- retry handling
- run tracking

## Environment Setup

### 1. Create and activate environment

```powershell
conda activate project_data
```

### 2. Install dependencies

```powershell
pip install -r requirements.txt
```

### 3. Configure `.env`

Create a `.env` file in the project root.

Example:

```env
GEMINI_API_KEY=your_gemini_api_key_here
OLLAMA_MODEL=qwen2.5:7b
OLLAMA_BASE_URL=http://localhost:11434

KAFKA_BROKER=localhost:9092
KAFKA_TOPIC_RAW_BATCHES=raw_healthcare_batches
KAFKA_CONSUMER_GROUP=mongo-batch-writer
KAFKA_LOG_LEVEL=INFO

MONGODB_URI=your_mongodb_connection_string_here
MONGODB_DB_NAME=deprojectgroup1
MONGODB_COLLECTION=raw_healthcare_batches

NEON_DB_URL=postgresql://username:password@host/database?sslmode=require
NEON_TABLE_NAME=healthcare_data

DATA_API_URL=http://localhost:8001/data
```

## External Services You Need

Before running the project, make sure these are ready:

- Apache Kafka running locally
- MongoDB
- Neon PostgreSQL
- Gemini API key or Ollama fallback

### Optional Ollama startup

If you want local fallback generation, start Ollama first:

```powershell
ollama serve
```

If `ollama` is not on PATH, use the full executable path.

## Validation Outputs

The pipeline writes reports here:

- before-transformation summary:
  - `validation/result_before_transformation/`
- after-transformation summary:
  - `validation/result_after_transformation/`
- quarantined rows:
  - `validation/qurantine/`

Important after-validation behavior:

- rows with `Need Doctor Evaluation` in diagnosis fields are quarantined
- rows with remaining null values are quarantined
- duplicate batches are quarantined as full batches with:
  - `duplicate-<batch_id>_qurantine.csv`

## Current `pipeline.py` Behavior

Right now, `pipeline.py` is configured for **Kafka raw-ingestion testing** in `__main__`.

That means it currently starts:

- Kafka consumer to Mongo
- data generator API
- generation thread

It does **not** currently start:

- Mongo-to-Neon processing
- validation thread
- backend/frontend dashboard

When you run:

```powershell
python pipeline.py
```

it currently prints:

```text
Kafka generation testing is running with consumer to Mongo.
```

So the current default test path is:

```text
API -> Kafka -> MongoDB
```

## Step-by-Step Run Guide

## Option A: Run Current Kafka Ingestion Test Through `pipeline.py`

This matches the current `pipeline.py` default mode.

### Terminal 1: Start Kafka server

From your Kafka installation, start the broker.

Example:

```powershell
kafka-server-start.bat C:\kafka\config\kraft\server.properties
```

Keep this terminal open.

### Terminal 2: Run the pipeline

```powershell
python pipeline.py
```

This will:

1. start the Kafka consumer
2. start the generator API
3. generate batches continuously
4. publish them to Kafka
5. consume them from Kafka
6. store them in MongoDB

## Option B: Run Each Kafka Step Manually

Use this if you want more control during debugging.

### Terminal 1: Start Kafka server

```powershell
kafka-server-start.bat C:\kafka\config\kraft\server.properties
```

### Terminal 2: Start Kafka consumer

```powershell
python -m kafka_layer.kafka_consumer_to_mongo
```

### Terminal 3: Start generator API

```powershell
python -m uvicorn dataset_generator.api:app --host 0.0.0.0 --port 8001 --reload
```

### Terminal 4: Generate one or more batches

```powershell
Invoke-WebRequest -Uri "http://127.0.0.1:8001/data" -Method GET
```

Each successful call:

- generates a healthcare batch
- publishes it to Kafka
- consumer writes it into MongoDB

## Option C: Run Mongo-to-Neon Processing

After raw batches are present in MongoDB, you can process them through the existing downstream pipeline.

Current processing logic already exists in:

- `validate_data()`
- `process_batch_flow(batch)`

That downstream path does:

1. read batches from MongoDB
2. run before-validation
3. transform and impute values
4. run after-validation
5. quarantine failed rows
6. load passed rows to NeonDB

At the moment, this step is commented out in `pipeline.py` `__main__`, so if you want to run it from there again you will need to re-enable the validation thread.

## Option D: Run the Dashboard

### Start backend

```powershell
python -m uvicorn backend.backend:app --reload
```

Backend URL:

```text
http://127.0.0.1:8000
```

Analytics endpoint:

```text
http://127.0.0.1:8000/analytics
```

### Start frontend

```powershell
python -m streamlit run frontend/frontend.py
```

Frontend URL:

```text
http://127.0.0.1:8501
```

## Option E: View Prefect Logs

Start Prefect server in a separate terminal:

```powershell
python -m prefect server start
```

Then open:

```text
http://127.0.0.1:4200
```

You can then see:

- flow runs
- task runs
- retries
- logs

## What the Transformation Step Does

The transformation layer now focuses on normalization and imputation.

Examples:

- missing `gender` -> `Not declared`
- missing `date_of_birth` -> `Not declared`
- missing `first_name` / `last_name` -> `Not declared`
- missing `blood_group` -> `Not declared`
- missing `marital_status` -> `Not declared`
- missing `city` -> `Not declared`
- missing `country` -> `Pakistan`
- missing `severity` -> `Need Doctor Evaluation`
- unresolved diagnosis -> `Need Doctor Evaluation`
- missing numeric vitals -> integer batch mean
- missing `recorded_at` -> random existing timestamp from same batch
- `under treatment` status -> `Active`

## Backend and Frontend Notes

The backend now safely handles placeholder values like:

- `Not declared`

in fields such as:

- `date_of_birth`
- `age`

So analytics should not crash just because these placeholders exist in NeonDB.

The frontend:

- reads `/analytics`
- renders summary metrics, distributions, trends, comparisons, and clinical analytics
- refreshes automatically every 5 minutes

## Useful Commands

Generate latest `requirements.txt`:

```powershell
pip freeze > requirements.txt
```

Start Prefect UI:

```powershell
python -m prefect server start
```

Start backend only:

```powershell
python -m uvicorn backend.backend:app --reload
```

Start frontend only:

```powershell
python -m streamlit run frontend/frontend.py
```

Start Kafka consumer only:

```powershell
python -m kafka_layer.kafka_consumer_to_mongo
```

Start generator API only:

```powershell
python -m uvicorn dataset_generator.api:app --host 0.0.0.0 --port 8001 --reload
```

Start current pipeline mode:

```powershell
python pipeline.py
```

## Notes

- Kafka is now part of the raw ingestion path, so the broker must be running before Kafka-based generation will work.
- `pipeline.py` currently runs Kafka raw-ingestion testing by default, not the full downstream processing flow.
- Great Expectations is used in both validation stages.
- Prefect is used for flows, tasks, retries, and logging.
- NeonDB stores only rows that pass after-transformation validation.
