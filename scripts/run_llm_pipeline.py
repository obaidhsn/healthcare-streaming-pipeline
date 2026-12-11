
# Pipeline Flow
# Generate → Kafka (healthcare_raw) → Transform → Kafka (healthcare_clean) → Validate → Kafka (healthcare_validated) → Load → Neon




from ingestion.api_client import generate_healthcare_data
from streaming.producer import publish_batch
from transformations.transformations import clean_healthcare_data
from validation.validation import validate_data
from storage.loader import load_to_neon
from pathlib import Path



# Put your prompt here or import from config
BASE_PROMPT = (Path(__file__).resolve().parent.parent / "ingestion" / "base_prompt.txt").read_text(encoding="utf-8")


def run_pipeline(batch_id):
    print(f"\n Running pipeline for {batch_id}")

    # -----------------------------
    # 1. Generate data
    # -----------------------------
    data = generate_healthcare_data(BASE_PROMPT)

    if data is None:
        print(f"❌ Data generation failed for {batch_id}")
        return

    # -----------------------------
    # 2. Publish to Kafka (RAW)
    # -----------------------------
    publish_batch(data)
    print(f"✅ Published batch {batch_id} to Kafka (healthcare_raw)")

    # -----------------------------
    # 3. Transform → CLEAN (consumes from Kafka, publishes to healthcare_clean)
    # -----------------------------
    clean_healthcare_data()

    # -----------------------------
    # 4. Validate (consumes from healthcare_clean, publishes to healthcare_validated)
    # -----------------------------
    validate_data()

    # -----------------------------
    # 5. Load to Neon (consumes from healthcare_validated)
    # -----------------------------
    load_to_neon()

    print(f"✅ Pipeline completed for {batch_id}")


# -----------------------------
# Run multiple batches
# -----------------------------
if __name__ == "__main__":
    NUM_BATCHES = 2  # change as needed

    for i in range(1, NUM_BATCHES + 1):
        batch_id = f"batch_{i}"
        run_pipeline(batch_id)
