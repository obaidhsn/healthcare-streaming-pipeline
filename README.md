# DE-Project-Group1

## Run the Data Pipeline

This project uses a local API service plus a pipeline runner.

### Prerequisites

1. Install dependencies:
```bash
pip install -r requirements.txt
```

2. Configure `.env` in project root (example):
```env
GEMINI_API_KEY=your_gemini_api_key_here
OLLAMA_MODEL=qwen2.5:7b
OLLAMA_BASE_URL=http://localhost:11434

# PostgreSQL (update as needed)
POSTGRES_CONNECTION_STRING=postgresql://username:password@localhost:5432/your_database_name
```

3. Ensure PostgreSQL is running and reachable.

---

## Start the System (Two Terminals)

### Terminal 1: Start API service
```bash
python -m dataset_generator.api
```

### Terminal 2: Run pipeline
```bash
python pipeline.py
```

---

## What Happens

The pipeline will:

1. Fetch data from the API.
2. Save **raw data** in both:
   - CSV
   - Parquet
3. Clean and validate the data.
4. Save **processed data** in both:
   - CSV
   - Parquet
5. Load all final records into a PostgreSQL table.

---

## Notes

- Start the API first, then run the pipeline.
- If Gemini fails, fallback to Ollama (if configured).
- Check output folders and logs after each run.