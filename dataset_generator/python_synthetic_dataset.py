from faker import Faker
import random
import json
from datetime import datetime

fake = Faker("en_PK")  # Pakistan locale
Faker.seed(42)
random.seed(42)

CITIES = ["Karachi", "Lahore", "Islamabad", "Rawalpindi",
          "Faisalabad", "Multan", "Peshawar", "Quetta"]

DIAGNOSES = [
    ("E11", "Type 2 Diabetes"),
    ("I10", "Hypertension"),
    ("J45", "Asthma"),
    ("E78", "Hyperlipidemia"),
    ("K21", "GERD"),
    ("M54", "Back Pain"),
    ("N18", "Chronic Kidney Disease"),
    ("I25", "Coronary Artery Disease"),
    ("J44", "COPD"),
    ("M19", "Osteoarthritis"),
]
MARITAL_STATUS = ["Single", "Married", "Divorced", "Widowed"]
BLOOD_GROUPS = ["A+", "A-", "B+", "B-", "O+", "O-", "AB+", "AB-"]


# -----------------------------
# ANOMALY INJECTION
# -----------------------------
def corrupt(value, p=0.15):
    """Corrupt a value with probability p."""
    if random.random() < p:
        return random.choice([
            None,
            str(value),
            f" {value} ",
            str(value).upper() if isinstance(value, str) else value,
            "X"
        ])
    return value


# -----------------------------
# SINGLE PATIENT GENERATOR
# -----------------------------
def generate_single_patient() -> dict:
    """
    Generate one patient. Demographics are corrupted ONCE here and then
    frozen — every record for this patient will carry the exact same values.
    """
    dob = fake.date_of_birth(minimum_age=18, maximum_age=90)
    raw = {
        "patient_id":     f"PAT-{random.randint(100000, 999999)}",
        "first_name":     fake.first_name(),
        "last_name":      fake.last_name(),
        "gender":         random.choice(["Male", "Female", "Other"]),
        "marital_status": random.choice(MARITAL_STATUS),
        "date_of_birth":  dob.strftime("%Y-%m-%d"),
        "age":            datetime.now().year - dob.year,
        "blood_group":    random.choice(BLOOD_GROUPS),
        "city":           random.choice(CITIES),
        "country":        "Pakistan",
    }
    # Apply corruption once — values are frozen from this point on
    return {
        "patient_id":     raw["patient_id"],                        # ID never corrupted
        "first_name":     corrupt(raw["first_name"],     0.08),
        "last_name":      corrupt(raw["last_name"],      0.08),
        "gender":         corrupt(raw["gender"],         0.10),
        "marital_status": corrupt(raw["marital_status"], 0.08),
        "date_of_birth":  corrupt(raw["date_of_birth"],  0.05),
        "age":            corrupt(raw["age"],             0.05),
        "blood_group":    corrupt(raw["blood_group"],    0.08),
        "city":           corrupt(raw["city"],            0.10),
        "country":        raw["country"],                           # country never corrupted
    }


# -----------------------------
# GLOBAL REPEAT PATIENT POOL
# -----------------------------
# Patients in this pool persist across all batches with unchanged demographics.
REPEAT_PATIENT_POOL: list = []


def get_repeat_patients(k: int) -> list:
    """Return k patients from the global pool, growing it as needed."""
    global REPEAT_PATIENT_POOL
    while len(REPEAT_PATIENT_POOL) < k:
        REPEAT_PATIENT_POOL.append(generate_single_patient())
    return random.sample(REPEAT_PATIENT_POOL, k)


# -----------------------------
# VITALS GENERATOR
# -----------------------------
def generate_vitals() -> dict:
    return {
        "heart_rate":        random.randint(55, 110),
        "systolic_bp":       random.randint(95, 140),
        "diastolic_bp":      random.randint(60, 95),
        "temperature":       round(random.uniform(36.2, 38.5), 1),
        "respiratory_rate":  random.randint(12, 22),
        "oxygen_saturation": random.randint(90, 100),
        "blood_glucose":     random.randint(70, 180),
        "bmi":               round(random.uniform(18, 35), 1),
    }


# -----------------------------
# SINGLE RECORD BUILDER
# -----------------------------
def build_record(batch_id: str, patient: dict) -> dict:
    """
    Build one clinical visit record for a patient.
    Demographics are copied as-is (already frozen); only clinical/vitals are fresh.
    """
    diag_code, diag_name = random.choice(DIAGNOSES)
    return {
        "batch_id": batch_id,

        # --- demographics (frozen per patient, never re-corrupted) ---
        "patient_id":     patient["patient_id"],
        "first_name":     patient["first_name"],
        "last_name":      patient["last_name"],
        "gender":         patient["gender"],
        "marital_status": patient["marital_status"],
        "date_of_birth":  patient["date_of_birth"],
        "age":            patient["age"],
        "blood_group":    patient["blood_group"],
        "city":           patient["city"],
        "country":        patient["country"],

        # --- clinical (can vary per visit) ---
        "diagnosis_id":            f"DIAG-{random.randint(100000, 999999)}",
        "diagnosis_code":          corrupt(diag_code, 0.05),
        "diagnosis_name":          corrupt(diag_name, 0.05),
        "diagnosis_date":          fake.date_between(start_date="-5y", end_date="today").strftime("%Y-%m-%d"),
        "severity":                random.choice(["Mild", "Moderate", "Severe"]),
        "status":                  random.choice(["active", "resolved", "under treatment"]),
        "disease_recovery_status": random.choice(["Recovered", "Not Recovered"]),

        # --- vitals (always fresh per visit) ---
        "vital_id":    f"VITAL-{random.randint(100000, 999999)}",
        "recorded_at": fake.date_time_this_year().strftime("%Y-%m-%dT%H:%M:%S"),
        **generate_vitals(),
    }


# -----------------------------
# BATCH GENERATOR
# -----------------------------
def generate_batch() -> dict:
    """
    Each batch contains 10–15 records structured as:
      • 1–3 repeating patients  → pulled from the global pool (same demographics every batch)
                                  each gets 2+ visit records so the repeat is observable
      • Remaining slots         → brand-new patients with exactly 1 record each
    Records are shuffled before returning.
    """
    print("Generating new batch of healthcare data...")
    batch_id      = f"BATCH-{random.randint(100000, 999999)}"
    total_records = random.randint(10, 15)

    # ── Repeating patients ──────────────────────────────────────────────────
    n_repeating        = random.randint(1, 3)
    repeating_patients = get_repeat_patients(n_repeating)

    records = []

    # Give each repeating patient 2–3 visit records
    for patient in repeating_patients:
        n_visits = random.randint(2, 3)
        for _ in range(n_visits):
            records.append(build_record(batch_id, patient))

    # ── New patients ────────────────────────────────────────────────────────
    # Fill remaining slots with fresh patients (1 record each)
    records_so_far = len(records)
    n_new          = max(0, total_records - records_so_far)

    for _ in range(n_new):
        new_patient = generate_single_patient()
        records.append(build_record(batch_id, new_patient))

    # Shuffle so repeating records aren't obviously grouped
    random.shuffle(records)

    print(
        f"  → Batch {batch_id}: {len(records)} total records | "
        f"{n_repeating} repeating patient(s) | {n_new} new patient(s)."
    )
    return {"batch_id": batch_id, "records": records}


# -----------------------------
# RUN
# -----------------------------
if __name__ == "__main__":
    # Generate 3 batches to demonstrate cross-batch patient repeats
    all_batches = [generate_batch() for _ in range(3)]
    print(json.dumps(all_batches, indent=2))