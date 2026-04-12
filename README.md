# DE-Project-Group1

## Step 1: Generate Synthetic Data

This project currently generates synthetic data using:
- Gemini as the primary model
- Ollama as the fallback model if Gemini has a transport or HTTP failure

### Files Used

- Main generator: `synthethic_data_generator/main.py`
- Fallback setup notebook: `synthethic_data_generator/fallback_model_download.ipynb`
- Environment config: `.env`

### Prerequisites

1. Install Python dependencies:

```bash
pip install requests python-dotenv
```

2. Fill the `.env` file in the project root:

```env
GEMINI_API_KEY=your_gemini_api_key_here
OLLAMA_MODEL=qwen2.5:7b
OLLAMA_BASE_URL=http://localhost:11434
```

3. Make sure Ollama is available for fallback.

If Ollama or the fallback model is not ready yet, run:
- `synthethic_data_generator/fallback_model_download.ipynb`

This notebook installs Ollama on Windows if needed, starts the local Ollama service, and downloads the fallback model.

### Current Test Configuration

The current test run in `main.py` is set to:
- `TOTAL_BATCHES = 5`
- `ROWS_PER_BATCH = 10`

That means one run will attempt to generate 5 batch files with 10 rows each.

### File To Run

Run this file to generate the dataset:

```bash
python synthethic_data_generator/main.py
```

Run it from the project root:

```bash
cd DE-Project-Group1
python synthethic_data_generator/main.py
```

### Output Locations

- CSV batch files are written to: `Data/`
- Raw invalid outputs are written to: `synthethic_data_generator/raw_output/`
- Run logs are written to: `.git/logs/synthetic_data_generator.log`

### Notes

- `main.py` clears previous batch outputs before each new run.
- The prompt can be changed directly inside `synthethic_data_generator/main.py`.
- If Gemini fails because of timeout, connection issue, or non-2xx response, the script tries Ollama automatically.
