import pandas as pd
from pathlib import Path


def process_healthcare_data(data, batch_id):
    patients_list = []
    diagnosis_list = []
    vitals_list = []

    # -----------------------------
    # 1. Flatten JSON
    # -----------------------------
    for p in data["patients"]:
        patient_id = p["patient_id"]

        # Patients table
        patients_list.append({
            "patient_id": patient_id,
            "first_name": p.get("first_name"),
            "last_name": p.get("last_name"),
            "gender": p.get("gender"),
            "date_of_birth": p.get("date_of_birth"),
            "blood_group": p.get("blood_group"),
            "city": p.get("city"),
            "country": p.get("country"),
        })

        # Diagnosis table
        for d in p.get("diagnosis", []):
            diagnosis_list.append({
                "diagnosis_id": d.get("diagnosis_id"),
                "patient_id": patient_id,
                "diagnosis_name": d.get("diagnosis_name"),
                "severity": d.get("severity"),
                "status": d.get("status"),
            })

        # Vitals table
        for v in p.get("vitals", []):
            vitals_list.append({
                "vital_id": v.get("vital_id"),
                "patient_id": patient_id,
                "heart_rate": v.get("heart_rate"),
                "bmi": v.get("bmi"),
            })

    # -----------------------------
    # 2. Create DataFrames
    # -----------------------------
    df_patients = pd.DataFrame(patients_list)
    df_diagnosis = pd.DataFrame(diagnosis_list)
    df_vitals = pd.DataFrame(vitals_list)

    # -----------------------------
    # 3. Merge DataFrames
    # -----------------------------
    # df = df_patients.merge(df_diagnosis, on="patient_id", how="left")
    # df = df.merge(df_vitals, on="patient_id", how="left")

    # Take only ONE diagnosis per patient
    df_diagnosis = df_diagnosis.drop_duplicates(subset=["patient_id"])
    
    # Take only ONE vital per patient
    df_vitals = df_vitals.drop_duplicates(subset=["patient_id"])
    
    # Merge safely (1-to-1 now)
    df = df_patients.merge(df_diagnosis, on="patient_id", how="left")
    df = df.merge(df_vitals, on="patient_id", how="left")

    # -----------------------------
    # 4. Save ONLY final merged CSV
    # -----------------------------
    output_path = Path("data/raw")
    output_path.mkdir(parents=True, exist_ok=True)

    file_path = output_path / f"raw_{batch_id}.csv"
    df.to_csv(file_path, index=False)

    print(f"File saved at: {file_path}")

    return df


# -----------------------------
# Entry point
# -----------------------------
if __name__ == "__main__":
    from your_module import generate_healthcare_data, BASE_PROMPT

    data = generate_healthcare_data(BASE_PROMPT)

    process_healthcare_data(data, batch_id="batch_1")
