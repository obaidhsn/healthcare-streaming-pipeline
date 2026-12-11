import pandas as pd
import psycopg2
import os
from streaming.consumer import consume_batch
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
    INSERT INTO healthcare_data (
        batch_id, patient_id, first_name, last_name, gender,
        date_of_birth, age, blood_group, marital_status, city, country,
        diagnosis_id, diagnosis_code, diagnosis_name, diagnosis_date,
        severity, status, disease_recovery_status,
        vital_id, recorded_at,
        heart_rate, systolic_bp, diastolic_bp, temperature,
        respiratory_rate, oxygen_saturation, blood_glucose, bmi
    )
    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
    """

    values = [
        (
            getattr(row, 'batch_id', None),
            getattr(row, 'patient_id', None),
            getattr(row, 'first_name', None),
            getattr(row, 'last_name', None),
            getattr(row, 'gender', None),
            getattr(row, 'date_of_birth', None),
            getattr(row, 'age', None),
            getattr(row, 'blood_group', None),
            getattr(row, 'marital_status', None),
            getattr(row, 'city', None),
            getattr(row, 'country', None),
            getattr(row, 'diagnosis_id', None),
            getattr(row, 'diagnosis_code', None),
            getattr(row, 'diagnosis_name', None),
            getattr(row, 'diagnosis_date', None),
            getattr(row, 'severity', None),
            getattr(row, 'status', None),
            getattr(row, 'disease_recovery_status', None),
            getattr(row, 'vital_id', None),
            getattr(row, 'recorded_at', None),
            getattr(row, 'heart_rate', None),
            getattr(row, 'systolic_bp', None),
            getattr(row, 'diastolic_bp', None),
            getattr(row, 'temperature', None),
            getattr(row, 'respiratory_rate', None),
            getattr(row, 'oxygen_saturation', None),
            getattr(row, 'blood_glucose', None),
            getattr(row, 'bmi', None),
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
