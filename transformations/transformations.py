import pandas as pd
from pathlib import Path


def clean_healthcare_data(batch_id):
    # -----------------------------
    # 1. Load raw data
    # -----------------------------
    input_path = Path(f"data/raw/raw_{batch_id}.csv")
    df = pd.read_csv(input_path)

    # -----------------------------
    # 2. Basic Cleaning
    # -----------------------------

    # Remove duplicates
    df = df.drop_duplicates()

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
    # 3. Save cleaned data
    # -----------------------------
    output_path = Path("data/processed")
    output_path.mkdir(parents=True, exist_ok=True)

    file_path = output_path / f"clean_{batch_id}.csv"
    df.to_csv(file_path, index=False)

    print(f"\nCleaned file saved at: {file_path}")
    print("\nPreview:\n", df.head())

    return df


# -----------------------------
# Entry point
# -----------------------------
if __name__ == "__main__":
    clean_healthcare_data(batch_id="batch_1")
