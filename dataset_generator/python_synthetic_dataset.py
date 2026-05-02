from faker import Faker
import random
import json
from datetime import datetime, timedelta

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

BLOOD_GROUPS = ["A+", "A-", "B+", "B-", "O+", "O-", "AB+", "AB-"]

# -----------------------------
# PATIENT BASE (for repeats)
# -----------------------------
def generate_base_patients(n=6):
    patients = []
    for _ in range(n):
        dob = fake.date_of_birth(minimum_age=18, maximum_age=90)
        patients.append({
            "patient_id": f"PAT-{random.randint(100000,999999)}",
            "first_name": fake.first_name(),
            "last_name": fake.last_name(),
            "gender": random.choice(["Male", "Female"]),
            "date_of_birth": dob.strftime("%Y-%m-%d"),
            "age": datetime.now().year - dob.year,
            "blood_group": random.choice(BLOOD_GROUPS),
            "city": random.choice(CITIES),
            "country": "Pakistan"
        })
    return patients


# -----------------------------
# ANOMALY INJECTION
# -----------------------------
def corrupt(value, p=0.15):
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
# VITALS GENERATOR
# -----------------------------
def generate_vitals():
    return {
        "heart_rate": random.randint(55, 110),
        "systolic_bp": random.randint(95, 140),
        "diastolic_bp": random.randint(60, 95),
        "temperature": round(random.uniform(36.2, 38.5), 1),
        "respiratory_rate": random.randint(12, 22),
        "oxygen_saturation": random.randint(90, 100),
        "blood_glucose": random.randint(70, 180),
        "bmi": round(random.uniform(18, 35), 1),
    }


# -----------------------------
# BATCH GENERATOR
# -----------------------------
def generate_batch():
    print("Generating new batch of healthcare data...")
    batch_id = f"BATCH-{random.randint(100000,999999)}"

    base_patients = generate_base_patients()
    repeat_patients = random.sample(base_patients, k=random.randint(2, 3))

    records = []
    total = random.randint(10, 15)

    for i in range(total):
        patient = repeat_patients[i % len(repeat_patients)] if i < 5 else random.choice(base_patients)
        diag_code, diag_name = random.choice(DIAGNOSES)

        vitals = generate_vitals()

        record = {
            "batch_id": batch_id,
            "patient_id": patient["patient_id"],

            "first_name": corrupt(patient["first_name"], 0.08),
            "last_name": corrupt(patient["last_name"], 0.08),
            "gender": corrupt(patient["gender"], 0.10),
            "date_of_birth": corrupt(patient["date_of_birth"], 0.05),
            "age": corrupt(patient["age"], 0.05),
            "blood_group": corrupt(patient["blood_group"], 0.08),
            "city": corrupt(patient["city"], 0.10),
            "country": "Pakistan",
            "marital_status": random.choice(["Married", "Single","Divorced"]),

            "diagnosis_id": f"DIAG-{random.randint(100000,999999)}",
            "diagnosis_code": corrupt(diag_code, 0.05),
            "diagnosis_name": corrupt(diag_name, 0.05),
            "diagnosis_date": fake.date_between(start_date="-5y", end_date="today").strftime("%Y-%m-%d"),
            "severity": random.choice(["Mild", "Moderate", "Severe"]),
            "status": random.choice(["active", "resolved", "under treatment"]),
            "disease_recovery_status": random.choice(["Recovered", "Not Recovered"]),

            "vital_id": f"VITAL-{random.randint(100000,999999)}",
            "recorded_at": fake.date_time_this_year().strftime("%Y-%m-%dT%H:%M:%S"),

            **vitals
        }

        records.append(record)

    print(f"Generated batch {batch_id} with {len(records)} records (including repeats and anomalies).")
    return {
        "batch_id": batch_id,
        "records": records
    }


# -----------------------------
# RUN
# -----------------------------
if __name__ == "__main__":
    data = generate_batch()
    print(json.dumps(data, indent=2))