# DE-Project-Group1

End-to-end healthcare data engineering pipeline.

**Stack**: FastAPI + Kafka + MongoDB + Prefect + PostgreSQL (Neon) + Streamlit

```text
Generator API -> Kafka -> MongoDB -> Prefect -> Validation -> Transformation -> Validation -> NeonDB
                                    |                                        |
                                    +---- quarantine bad rows to MongoDB <---+
```

## Project Structure

```text
dataset_generator/
  generators/          Gemini, Ollama, Python (Faker) providers
  api.py               FastAPI data generation endpoint
  client.py            Orchestrates fallback: Gemini -> Ollama -> Python

kafka_layer/
  kafka_producer.py    Publish batches to Kafka
  kafka_consumer_to_mongo.py  Consume to MongoDB (with created_at)

ingestion_from_mongo/
  fetch_mongo_data.py  Batch reader

validation/
  constants.py         Shared validation constants
  utils.py             GX helpers + MongoDB summary saver
  base.py              BaseValidator with shared type-checking
  before.py            Pre-transformation strict validation
  after.py             Post-transformation validation + quarantine logic

storage/
  postgresql_handler.py  Raw insert + split into demographics / diagnosis / vitals

transformations/
  transformations.py     Data cleaning & imputation

orchestrarion/
  tasks/                 Modular Prefect tasks (generate, validate, transform, quarantine, storage)
  prefect_flows.py       Prefect flows

backend/               FastAPI analytics API
frontend/              Streamlit dashboard
```

## Setup

```powershell
pip install -r requirements.txt
```

Create `.env` in project root:

```env
GEMINI_API_KEY=your_key
OLLAMA_MODEL=qwen2.5:7b
OLLAMA_BASE_URL=http://localhost:11434

KAFKA_BROKER=localhost:9092
KAFKA_TOPIC_RAW_BATCHES=raw_healthcare_batches
KAFKA_CONSUMER_GROUP=mongo-batch-writer

MONGODB_URI=your_connection_string
MONGODB_DB_NAME=deprojectgroup1

NEON_DB_URL=postgresql://user:pass@host/db?sslmode=require
DATA_API_URL=http://localhost:8001/data
```

## Prerequisites

- Kafka broker running
- MongoDB accessible
- Neon PostgreSQL accessible
- Gemini API key or Ollama running

## Running

Run each in a **separate terminal**:

| Terminal | Command | Purpose |
|---|---|---|
| 1 | `python run_api.py` | Start data generator API on `:8001` |
| 2 | `python run_consumer.py` | Start Kafka consumer writing to MongoDB |
| 3 | `python run_pipeline.py` | Run Prefect pipeline loop (poll MongoDB -> validate -> transform -> validate -> load Neon) |

Or start components manually:

```powershell
# Generator API
python -m uvicorn dataset_generator.api:app --host 0.0.0.0 --port 8001

# Kafka consumer
python -m kafka_layer.kafka_consumer_to_mongo

# Prefect pipeline
python pipeline.py

# Dashboard backend
python -m uvicorn backend.backend:app --reload

# Dashboard frontend
python -m streamlit run frontend/frontend.py
```

## Data Generation Fallback

API tries LLMs in order with **30s timeouts**:

1. **Gemini** (`gemini-2.0-flash`)
2. **Ollama** (local model)
3. **Python / Faker** (synthetic fallback)

## Validation

| Stage | What it does | Output |
|---|---|---|
| **Before** | Strict checks on raw data | CSV + MongoDB `validation_summaries` |
| **After** | Checks on cleaned data + quarantine logic | CSV + MongoDB `validation_summaries` |

Quarantined rows go to:
- `validation/qurantine/*.csv` (local)
- MongoDB `quarantine_batches` collection (per batch)

## PostgreSQL Schema

| Table | Contents |
|---|---|
| `raw_healthcare_data` | All rows as-received |
| `demographics` | Clean patient profiles (deduplicated on `patient_id`) |
| `diagnosis` | Clean diagnosis records |
| `vitals` | Clean vital signs |

## Notes

- On startup, the pipeline **backfills** any MongoDB batches not yet in PostgreSQL
- `pipeline.py` polls MongoDB for new batches continuously after backfill
- Duplicate `patient_id` in `demographics` is skipped and quarantined
- `created_at` timestamps are added in UTC at Kafka consumption time
- Great Expectations is used for both validation stages
- Prefect handles task retries and logging
