from ingestion.api_client import generate_healthcare_data
from conversion.conversion_csv import process_healthcare_data
from transformations.transformations import clean_healthcare_data
from validation.validation import validate_data
from storage.loader import load_to_neon
from pathlib import Path

# Put your prompt here or import from config
BASE_PROMPT = Path("base_prompt_2.txt").read_text(encoding="utf-8")


def run_pipeline(batch_id):
    print(f"\n🚀 Running pipeline for {batch_id}")

    # -----------------------------
    # 1. Generate data
    # -----------------------------
    data = generate_healthcare_data(BASE_PROMPT)

    if data is None:
        print(f"❌ Data generation failed for {batch_id}")
        return

    # -----------------------------
    # 2. Convert → RAW
    # -----------------------------
    process_healthcare_data(data, batch_id)

    # -----------------------------
    # 3. Transform → CLEAN
    # -----------------------------
    clean_healthcare_data(batch_id)

    # -----------------------------
    # 4. Validate
    # -----------------------------
    validate_data(batch_id)

    # -----------------------------
    # 5. Load to Neon (if valid)
    # -----------------------------
    load_to_neon(batch_id)

    print(f"✅ Pipeline completed for {batch_id}")


# -----------------------------
# Run multiple batches
# -----------------------------
if __name__ == "__main__":
    NUM_BATCHES = 3  # change as needed

    for i in range(1, NUM_BATCHES + 1):
        batch_id = f"batch_{i}"
        run_pipeline(batch_id)
