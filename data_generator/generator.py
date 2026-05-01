"""
Random healthcare data generator using Faker.
Produces synthetic RAW batch data matching the base_prompt.txt schema.
~30-40% records contain realistic imperfections for ETL testing.
"""

import random
import json
import uuid
from datetime import datetime, timedelta
from faker import Faker

fake = Faker()

# ---------------------------------------------------------------------------
# CONFIG
# ---------------------------------------------------------------------------
RECORDS_PER_BATCH_MIN = 10
RECORDS_PER_BATCH_MAX = 20
DIRTY_RECORD_RATIO = 0.35  # ~30-40% dirty records

PAKISTANI_CITIES = [
    "Karachi", "Lahore", "Islamabad", "Rawalpindi",
    "Faisalabad", "Multan", "Peshawar", "Quetta",
    "Sialkot", "Gujranwala", "Hyderabad"
]

DIAGNOSES = [
    ("E11", "Type 2 Diabetes"),
    ("I10", "Hypertension"),
    ("J45", "Asthma"),
    ("E78", "Hyperlipidemia"),
    ("J18", "Pneumonia"),
    ("K21", "GERD"),
    ("N18", "Chronic Kidney Disease"),
    ("M79", "Fibromyalgia"),
    ("F32", "Major Depressive Disorder"),
    ("G20", "Parkinsons Disease"),
]

BLOOD_GROUPS = ["A+", "A-", "B+", "B-", "O+", "O-", "AB+", "AB-"]

GENDERS = ["Male", "Female", "Other"]

SEVERITY_LEVELS = ["Mild", "Moderate", "Severe", "Critical"]

STATUS_LEVELS = ["Active", "Inactive", "Under Observation", "Resolved"]

RECOVERY_STATUS = ["Recovered", "Not Recovered"]

MARITAL_STATUS = ["Single", "Married", "Divorced", "Widowed"]


# ---------------------------------------------------------------------------
# HELPERS
# ---------------------------------------------------------------------------

def random_date(start_year=1950, end_year=2005):
    """Return a random date as string YYYY-MM-DD."""
    start = datetime(start_year, 1, 1)
    end = datetime(end_year, 12, 31)
    delta = end - start
    random_days = random.randint(0, int(delta.total_seconds() // 86400))
    return (start + timedelta(days=random_days)).strftime("%Y-%m-%d")


def random_timestamp(start_days_ago=30, end_days_ago=0):
    """Return a random ISO timestamp within the last N days."""
    start = datetime.now() - timedelta(days=start_days_ago)
    end = datetime.now() - timedelta(days=end_days_ago)
    # Ensure start is earlier than end
    if start > end:
        start, end = end, start
    delta = end - start
    random_secs = random.randint(0, int(delta.total_seconds()))
    return (start + timedelta(seconds=random_secs)).strftime("%Y-%m-%dT%H:%M:%S")


def maybe_null(value, null_prob=0.08):
    """Randomly replace a value with null."""
    if random.random() < null_prob:
        return None
    return value


def dirty_string(value, dirty_prob=0.25):
    """Add random imperfections to a string."""
    if random.random() < dirty_prob:
        mutation = random.choice([
            lambda x: x.lower(),
            lambda x: x.upper(),
            lambda x: f"  {x}  ",
            lambda x: x + " ",
            lambda x: x[0] if len(x) > 0 else x,
        ])
        return mutation(value)
    return value


def dirty_number(value, dirty_prob=0.15):
    """Occasionally return number as string."""
    if random.random() < dirty_prob:
        return str(value)
    return value


def dirty_category(value, valid_set, dirty_prob=0.2):
    """Occasionally inject an invalid category."""
    if random.random() < dirty_prob:
        invalid = random.choice(["Unknown", "X", "N/A", "", None])
        return invalid
    return value


# ---------------------------------------------------------------------------
# RECORD GENERATORS
# ---------------------------------------------------------------------------

def calculate_age(dob_str):
    """Calculate age from date_of_birth string."""
    dob = datetime.strptime(dob_str, "%Y-%m-%d")
    today = datetime.now()
    return today.year - dob.year - ((today.month, today.day) < (dob.month, dob.day))


def generate_clean_record(batch_id, patient_id, diagnosis_id, vital_id):
    """Generate a single clean record."""
    dob = random_date(1950, 2005)
    diagnosis_date = random_date(2020, 2024)
    recorded_at = random_timestamp(0, 30)

    return {
        "batch_id": batch_id,
        "patient_id": patient_id,
        "first_name": fake.first_name(),
        "last_name": fake.last_name(),
        "gender": random.choice(GENDERS),
        "date_of_birth": dob,
        "age": calculate_age(dob),
        "blood_group": random.choice(BLOOD_GROUPS),
        "marital_status": random.choice(MARITAL_STATUS),
        "city": random.choice(PAKISTANI_CITIES),
        "country": "Pakistan",
        "diagnosis_id": diagnosis_id,
        "diagnosis_code": random.choice(DIAGNOSES)[0],
        "diagnosis_name": random.choice(DIAGNOSES)[1],
        "diagnosis_date": diagnosis_date,
        "severity": random.choice(SEVERITY_LEVELS),
        "status": random.choice(STATUS_LEVELS),
        "disease_recovery_status": random.choice(RECOVERY_STATUS),
        "vital_id": vital_id,
        "recorded_at": recorded_at,
        "heart_rate": random.randint(55, 110),
        "systolic_bp": random.randint(95, 140),
        "diastolic_bp": random.randint(60, 95),
        "temperature": round(random.uniform(36.1, 37.5), 1),
        "respiratory_rate": random.randint(12, 20),
        "oxygen_saturation": round(random.uniform(94.0, 100.0), 1),
        "blood_glucose": round(random.uniform(70.0, 140.0), 1),
        "bmi": round(random.uniform(18.0, 35.0), 1),
    }


def generate_dirty_record(batch_id, patient_id, diagnosis_id, vital_id):
    """Generate a record with realistic imperfections (~30-40% of data)."""
    rec = generate_clean_record(batch_id, patient_id, diagnosis_id, vital_id)

    # 1. Missing values (nulls)
    rec["last_name"] = maybe_null(rec["last_name"], 0.15)
    rec["blood_group"] = maybe_null(rec["blood_group"], 0.1)
    rec["marital_status"] = maybe_null(rec["marital_status"], 0.12)

    # 2. Wrong data types (numbers as strings)
    rec["heart_rate"] = dirty_number(rec["heart_rate"], 0.2)
    rec["bmi"] = dirty_number(rec["bmi"], 0.15)
    rec["systolic_bp"] = dirty_number(rec["systolic_bp"], 0.18)

    # 3. Inconsistent casing / extra spaces
    if rec["gender"] is not None:
        rec["gender"] = dirty_string(rec["gender"], 0.3)
    if rec["first_name"] is not None:
        rec["first_name"] = dirty_string(rec["first_name"], 0.2)
    if rec["city"] is not None:
        rec["city"] = dirty_string(rec["city"], 0.25)

    # 4. Invalid categories
    rec["severity"] = dirty_category(rec["severity"], SEVERITY_LEVELS, 0.15)
    rec["status"] = dirty_category(rec["status"], STATUS_LEVELS, 0.15)

    # 5. Slightly abnormal vitals (but still plausible)
    if random.random() < 0.2:
        rec["heart_rate"] = random.randint(130, 160)
    if random.random() < 0.15:
        rec["bmi"] = round(random.uniform(35.0, 45.0), 1)
    if random.random() < 0.1:
        rec["oxygen_saturation"] = round(random.uniform(85.0, 93.0), 1)

    return rec


# ---------------------------------------------------------------------------
# BATCH GENERATOR
# ---------------------------------------------------------------------------

def generate_batch(batch_id=None, num_records=None):
    """
    Generate a complete batch matching the base_prompt.txt schema.

    Parameters
    ----------
    batch_id : str, optional
        Identifier for the batch. Auto-generated if not provided.
    num_records : int, optional
        Number of records. Random 10-20 if not provided.

    Returns
    -------
    dict
        {"batch_id": str, "records": [...]}
    """
    if batch_id is None:
        batch_id = f"BATCH-{random.randint(100000, 999999)}"

    if num_records is None:
        num_records = random.randint(RECORDS_PER_BATCH_MIN, RECORDS_PER_BATCH_MAX)

    num_dirty = int(num_records * DIRTY_RECORD_RATIO)
    num_clean = num_records - num_dirty

    records = []

    # Re-use some patient_ids to simulate real-world duplicates
    patient_ids = [f"PAT-{random.randint(100000, 999999)}" for _ in range(num_records)]
    # Force a few duplicates
    if num_records > 3:
        dup_idx = random.sample(range(num_records), k=min(2, num_records // 3))
        for idx in dup_idx:
            patient_ids[idx] = patient_ids[0]

    # Generate clean records
    for i in range(num_clean):
        rec = generate_clean_record(
            batch_id=batch_id,
            patient_id=patient_ids[i],
            diagnosis_id=f"DIAG-{random.randint(100000, 999999)}",
            vital_id=f"VITAL-{random.randint(100000, 999999)}",
        )
        records.append(rec)

    # Generate dirty records
    for i in range(num_dirty):
        rec = generate_dirty_record(
            batch_id=batch_id,
            patient_id=patient_ids[num_clean + i],
            diagnosis_id=f"DIAG-{random.randint(100000, 999999)}",
            vital_id=f"VITAL-{random.randint(100000, 999999)}",
        )
        records.append(rec)

    # Shuffle so dirty/clean are mixed
    random.shuffle(records)

    return {
        "batch_id": batch_id,
        "records": records
    }


# ---------------------------------------------------------------------------
# ENTRY POINT
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    batch = generate_batch(batch_id="batch_demo")
    print(json.dumps(batch, indent=2, default=str))
    print(f"\nGenerated {len(batch['records'])} records")
    dirty_count = sum(1 for r in batch["records"] if r.get("first_name") and r["first_name"] != r["first_name"].strip())
    print(f"Sample dirty records: {dirty_count} detected (spacing issues)")
