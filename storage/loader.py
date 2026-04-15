import pandas as pd
import psycopg2
import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()


def load_to_neon(batch_id):
    # -----------------------------
    # 1. Check validation report
    # -----------------------------
    report_path = Path(f"validation/results/report_{batch_id}.csv")
    report_df = pd.read_csv(report_path)

    # If any check failed → skip batch
    if not report_df["passed"].all():
        print(f"Batch {batch_id} failed validation. Skipping...")
        return

    print(f"Batch {batch_id} passed validation. Loading to Neon...")

    # -----------------------------
    # 2. Load cleaned data
    # -----------------------------
    data_path = Path(f"data/processed/clean_{batch_id}.csv")
    df = pd.read_csv(data_path)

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

    print(f"Batch {batch_id} successfully loaded into Neon.")


# -----------------------------
# Entry point
# -----------------------------
if __name__ == "__main__":
    load_to_neon(batch_id="batch_1")
