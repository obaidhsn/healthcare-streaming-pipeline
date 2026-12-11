import pandas as pd
from streaming.consumer import consume_batch
from streaming.producer import publish_clean_batch


def clean_healthcare_data():
    """
    Clean and transform healthcare data from Kafka (healthcare_raw).

    Consumes the next available batch from healthcare_raw, cleans it,
    and publishes the cleaned batch to healthcare_clean.

    Returns
    -------
    dict
        The cleaned batch data ready for validation.
    """
    # -----------------------------
    # 1. Consume raw data from Kafka
    # -----------------------------
    batch = consume_batch(topic="healthcare_raw", timeout_ms=30000)

    if batch is None:
        print("No data received from Kafka")
        return None

    df = pd.DataFrame(batch["records"])

    # -----------------------------
    # 2. Basic Cleaning
    # -----------------------------

    # Remove duplicate patient_ids (keep first occurrence)
    df = df.drop_duplicates(subset=["patient_id"], keep="first")

    # Handle missing important fields
    df = df.dropna(subset=["patient_id", "first_name"])

    # Fix numeric columns (only if they exist)
    if "heart_rate" in df.columns:
        df["heart_rate"] = pd.to_numeric(df["heart_rate"], errors="coerce")

    if "bmi" in df.columns:
        df["bmi"] = pd.to_numeric(df["bmi"], errors="coerce")

    # Remove unrealistic values (only if columns exist)
    if "heart_rate" in df.columns:
        df = df[(df["heart_rate"] >= 40) & (df["heart_rate"] <= 180)]

    if "bmi" in df.columns:
        df = df[(df["bmi"] > 10) & (df["bmi"] < 60)]

    # Fix gender values (only if column exists)
    if "gender" in df.columns:
        df["gender"] = df["gender"].astype(str).str.strip().str.capitalize()
        df["gender"] = df["gender"].replace({"M": "Male", "F": "Female"})
        df["gender"] = df["gender"].where(
            df["gender"].isin(["Male", "Female", "Other"]), "Other"
        )

    # -----------------------------
    # 3. Publish cleaned data to Kafka
    # -----------------------------
    cleaned_batch = {
        "batch_id": batch.get("batch_id", "unknown"),
        "records": df.to_dict(orient="records")
    }

    publish_clean_batch(cleaned_batch)

    print(f"\nCleaned data published to Kafka for batch {batch.get('batch_id', 'unknown')}")
    print("\nPreview:\n", df.head())

    return cleaned_batch


# -----------------------------
# Entry point
# -----------------------------
if __name__ == "__main__":
    clean_healthcare_data()
