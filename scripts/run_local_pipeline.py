# Local Test Pipeline
# Uses local data generator (Faker) instead of API-based generation
# Generate → Kafka (healthcare_raw) → Transform → Kafka (healthcare_clean) → Validate → Kafka (healthcare_validated) → Load → Neon

from data_generator.generator import generate_batch
from streaming.producer import publish_batch
from transformations.transformations import clean_healthcare_data
from validation.validation import validate_data
from storage.loader import load_to_neon
import json


def run_local_pipeline(batch_id=None, num_records=15):
    """
    Run the full pipeline using local data generator (no API required).
    
    Parameters
    ----------
    batch_id : str, optional
        Identifier for the batch. Auto-generated if not provided.
    num_records : int, optional
        Number of records to generate. Default 15.
    """
    if batch_id is None:
        batch_id = f"batch_{num_records}"
    
    print(f"\n{'='*60}")
    print(f"Running LOCAL pipeline for {batch_id}")
    print(f"{'='*60}")

    # -----------------------------
    # 1. Generate data (local, no API)
    # -----------------------------
    print("\n[1/5] Generating synthetic healthcare data...")
    batch_data = generate_batch(batch_id=batch_id, num_records=num_records)
    
    print(f"✅ Generated {len(batch_data['records'])} records")
    print(f"   Batch ID: {batch_data['batch_id']}")
    
    # Show sample record
    if batch_data['records']:
        print(f"   Sample record keys: {list(batch_data['records'][0].keys())}")

    # -----------------------------
    # 2. Publish to Kafka (RAW)
    # -----------------------------
    print("\n[2/5] Publishing to Kafka (healthcare_raw)...")
    try:
        publish_batch(batch_data)
        print(f"✅ Published batch {batch_id} to Kafka (healthcare_raw)")
    except Exception as e:
        print(f"⚠️  Kafka publish failed: {e}")
        print("   Continuing with transformation step...")

    # -----------------------------
    # 3. Transform → CLEAN
    # -----------------------------
    print("\n[3/5] Transforming data (consumes from Kafka, publishes to healthcare_clean)...")
    try:
        clean_healthcare_data()
        print("✅ Transformation completed")
    except Exception as e:
        print(f"⚠️  Transformation failed: {e}")
        print("   Continuing with validation step...")

    # -----------------------------
    # 4. Validate
    # -----------------------------
    print("\n[4/5] Validating data (consumes from healthcare_clean, publishes to healthcare_validated)...")
    try:
        validate_data()
        print("✅ Validation completed")
    except Exception as e:
        print(f"⚠️  Validation failed: {e}")
        print("   Continuing with load step...")

    # -----------------------------
    # 5. Load to Neon
    # -----------------------------
    print("\n[5/5] Loading to Neon (consumes from healthcare_validated)...")
    try:
        load_to_neon()
        print("✅ Data loaded to Neon successfully")
    except Exception as e:
        print(f"⚠️  Load to Neon failed: {e}")

    print(f"\n{'='*60}")
    print(f"Pipeline completed for {batch_id}")
    print(f"{'='*60}\n")


# -----------------------------
# Run test
# -----------------------------
if __name__ == "__main__":
    import sys
    
    # Allow command line args
    num_records = 15
    if len(sys.argv) > 1:
        try:
            num_records = int(sys.argv[1])
        except ValueError:
            print("Usage: python -m scripts.run_local_pipeline [num_records]")
            sys.exit(1)
    
    print("🧪 LOCAL TEST PIPELINE (No API Required)")
    print("=" * 60)
    print("This pipeline uses the local Faker-based data generator")
    print("instead of calling external APIs (Gemini/Ollama).")
    print("=" * 60)
    
    run_local_pipeline(num_records=num_records)
