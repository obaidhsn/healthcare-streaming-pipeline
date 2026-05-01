import pandas as pd
import psycopg2
import os
from kafka.consumer import consume_batch
from dotenv import load_dotenv

load_dotenv()


def load_to_neon():
    """
    Load validated healthcare data from Kafka (healthcare_validated) to Neon PostgreSQL.

    Consumes the next available batch from healthcare_validated and loads it into Neon.
    """
    # -----------------------------
    # 1. Consume validated data from Kafka
    # -----------------------------
    batch = consume_batch(topic="healthcare_validated", timeout_ms=30000)

    if batch is None:
        print("No data received from Kafka")
        return

    # Check if validation is included in the batch
    validation = batch.get("validation", [])
    if validation:
        validation_df = pd.DataFrame(validation)

        # If any check failed → skip batch
        if not validation_df["passed"].all():
            print(f"Batch {batch.get('batch_id', 'unknown')} failed validation. Skipping...")
            return

    print(f"Batch {batch.get('batch_id', 'unknown')} passed validation. Loading to Neon...")

    # -----------------------------
    # 2. Load validated data
    # -----------------------------
    df = pd.DataFrame(batch["records"])

    # -----------------------------
    # 3. Connect to Neon
    # -----------------------------
    conn = psycopg2.connect(os.getenv("NEON_URL"))

    cursor = conn.cursor()

    # -----------------------------
    # 4. Insert data
    # -----------------------------
    query = """
    INSERT INTO healthcare_clean (
        patient_id, first_name, last_name, gender,
        date_of_birth, blood_group, city, country,
        diagnosis_id, diagnosis_name, severity, status,
        vital_id, heart_rate, bmi
    )
    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
    """

    values = [
        (
            row.patient_id,
            row.first_name,
            row.last_name,
            row.gender,
            row.date_of_birth,
            row.blood_group,
            row.city,
            row.country,
            row.diagnosis_id,
            row.diagnosis_name,
            row.severity,
            row.status,
            row.vital_id,
            row.heart_rate,
            row.bmi,
        )
        for row in df.itertuples(index=False)
    ]

    cursor.executemany(query, values)

    conn.commit()
    cursor.close()
    conn.close()

    print(f"Batch {batch.get('batch_id', 'unknown')} successfully loaded into Neon.")


# -----------------------------
# Entry point
# -----------------------------
if __name__ == "__main__":
    load_to_neon()
