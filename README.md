# Healthcare Streaming Pipeline

End-to-end data engineering pipeline using **Prefect** for orchestration, **Kafka** (KRaft mode) for intermediate storage, and **Neon PostgreSQL** as the final data warehouse. Synthetic healthcare data is generated locally with **Faker** — no external LLM APIs required.

## Architecture

```
+--------------+     +------------+     +------------------+     +-----------------+
| Faker        | --> | Kafka      | --> | Prefect Flow 2   | --> | Neon PostgreSQL |
| Generator    |     | (healthcare|     | Consume → Clean  |     |                 |
| (Flow 1)     |     | _raw)      |     | → Validate → Load|     |                 |
+--------------+     +------------+     +------------------+     +-----------------+
       ^
       | schedule (5 min)
       v
+--------------+
| Prefect      |
| Server + UI  |
+--------------+
```

### Services

| Service          | Description                                   | Port   |
|------------------|-----------------------------------------------|--------|
| **Kafka**        | KRaft-mode broker (no Zookeeper)              | 9092   |
| **Prefect Server** | Orchestration UI + API                        | 4200   |
| **Prefect Worker** | Executes scheduled flow runs                  | —      |
| **Backend**      | FastAPI REST API                              | 8000   |
| **Frontend**     | Streamlit dashboard                           | 8501   |

### Prefect Flows

| Flow                     | Schedule | Tasks                                              |
|--------------------------|----------|----------------------------------------------------|
| `generate_and_publish`   | 5 min    | Generate synthetic batch → Publish to Kafka        |
| `process_pipeline`       | 5 min    | Consume from Kafka → Clean → Validate → Load to Neon |

## Quick Start (Docker Compose)

### Prerequisites

- Docker & Docker Compose
- `.env` file configured (see `.env.example`)

### 1. Configure Environment

Copy `.env.example` to `.env` and fill in your values:

```bash
cp .env.example .env
```

Minimum required:

```env
# Neon PostgreSQL (pipeline target)
NEON_URL=postgresql://user:pass@neon-host/db

# Or local Postgres (for backend)
POSTGRES_CONNECTION_STRING=postgresql://user:pass@host:5432/db
POSTGRES_HOST=host.docker.internal
POSTGRES_PORT=5432
POSTGRES_DB=your_db
POSTGRES_USER=your_user
POSTGRES_PASSWORD=your_pass
```

Optional overrides:

```env
KAFKA_BROKER=kafka:9092
KAFKA_TOPIC=healthcare_raw
PREFECT_API_URL=http://prefect-server:4200/api
GENERATE_INTERVAL_SECONDS=300
PROCESS_INTERVAL_SECONDS=300
```

### 2. Start All Services

```bash
docker-compose up --build -d
```

### 3. Access Services

| Service          | URL                     |
|------------------|-------------------------|
| Prefect UI       | http://localhost:4200   |
| FastAPI Backend  | http://localhost:8000   |
| Streamlit App    | http://localhost:8501   |
| Kafka (internal) | `kafka:9092`            |

### 4. Monitor Pipeline Runs

Open the Prefect UI at http://localhost:4200 to see:
- Scheduled flow runs
- Task logs, retries, and state history
- Validation success / failure per batch

### 5. View Logs

```bash
# All services
docker-compose logs -f

# Specific service
docker-compose logs -f prefect-worker
docker-compose logs -f backend
```

## Manual / Local Development

If you prefer to run components individually:

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Start Kafka locally (or use Docker for just Kafka)
#    See streaming/ for standalone producer/consumer tests.

# 3. Run a single flow manually
python -c "from orchestration.flows.generate_flow import generate_and_publish; generate_and_publish()"
python -c "from orchestration.flows.process_flow import process_pipeline; process_pipeline()"

# 4. Start Prefect server & worker (in separate terminals)
prefect server start
prefect worker start -p docker-pool

# 5. Register deployments
python orchestration/deploy.py
```

## Project Structure

```
├── backend/              # FastAPI app (models, routes, CRUD)
├── frontend/             # Streamlit dashboard
├── data_generator/       # Faker-based synthetic healthcare generator
├── ingestion/            # Legacy LLM generator (Gemini/Ollama) + prompt
├── streaming/            # Kafka producer / consumer (quixstreams)
├── transformations/      # Data cleaning & type fixing
├── validation/           # Great Expectations validations
├── storage/              # PostgreSQL / Neon loader
├── conversion/           # JSON batch -> CSV conversion
├── orchestration/        # Prefect flows + deployment registration
├── scripts/              # One-off runners: local pipeline, seeding, DB check
├── docker/               # Per-service Dockerfiles
├── docker-compose.yml    # Full stack
├── config.py             # Env-driven settings
├── requirements*.txt     # All-in-one + per-service deps
└── .env.example          # Environment template (copy to .env)
```

### Scripts

```bash
python -m scripts.run_local_pipeline 15   # Faker -> Kafka -> clean -> validate -> load
python -m scripts.seed_patients           # seed sample patients for the API
python -m scripts.check_db_connection     # verify Postgres credentials
python -m scripts.run_llm_pipeline        # legacy Gemini/Ollama generator
```

## Data Generator Details

- **Location**: `data_generator/generator.py`
- **Library**: `Faker`
- **Batch size**: 10–20 records (configurable)
- **Dirty data**: ~30–40% records with realistic imperfections (nulls, typos, invalid ranges) for ETL testing
- **No external APIs**: Replaces previous Gemini + Ollama setup

## Kafka Details

- **Mode**: KRaft (no Zookeeper)
- **Topic**: `healthcare_raw`
- **Serialization**: JSON
- **Standalone tests**: `streaming/streaming.py`

## Validation

- **Framework**: Great Expectations
- **Checks**: Nulls, uniqueness, valid sets, numeric ranges
- **Reports**: Saved to `validation/results/`

## License

Built for AI620 Data Engineering coursework (LUMS). See `LICENSE`.
