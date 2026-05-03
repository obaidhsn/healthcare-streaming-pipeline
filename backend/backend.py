from datetime import datetime
import math
import os

from fastapi import FastAPI
import pandas as pd
from sqlalchemy import create_engine
from dotenv import load_dotenv
load_dotenv(override=True)

app = FastAPI()
engine = create_engine(os.getenv("NEON_DB_URL"))

def fetch_latest_data() -> pd.DataFrame:
    df = pd.read_sql(f"SELECT * FROM {os.getenv('NEON_TABLE_NAME')}", engine)

    df["date_of_birth"] = pd.to_datetime(df["date_of_birth"], errors="coerce")
    df["diagnosis_date"] = pd.to_datetime(df["diagnosis_date"], errors="coerce")
    df["recorded_at"] = pd.to_datetime(df["recorded_at"], errors="coerce")

    numeric_columns = [
        "age",
        "heart_rate",
        "systolic_bp",
        "diastolic_bp",
        "temperature",
        "respiratory_rate",
        "oxygen_saturation",
        "blood_glucose",
        "bmi",
    ]

    for column in numeric_columns:
        df[column] = pd.to_numeric(df[column], errors="coerce")

    return df


def count_data(df: pd.DataFrame, column: str):
    counts = df[column].value_counts().reset_index()
    counts.columns = ["label", "value"]
    return counts.to_dict(orient="records")


def grouped_count_data(df: pd.DataFrame, first_column: str, second_column: str):
    grouped = df.groupby([first_column, second_column]).size().reset_index(name="value")
    grouped.columns = ["x", "y", "value"]
    return grouped.to_dict(orient="records")


def monthly_count_data(df: pd.DataFrame, date_column: str):
    monthly = df.copy()
    monthly["label"] = monthly[date_column].dt.to_period("M").astype(str)
    monthly = monthly.groupby("label").size().reset_index(name="value")
    return monthly.to_dict(orient="records")


def monthly_average_data(df: pd.DataFrame, date_column: str, value_column: str):
    monthly = df.copy()
    monthly["label"] = monthly[date_column].dt.to_period("M").astype(str)
    monthly = monthly.groupby("label")[value_column].mean().round(2).reset_index(name="value")
    return monthly.to_dict(orient="records")


def age_band_data(df: pd.DataFrame):
    age_df = df.copy()
    age_df["label"] = pd.cut(
        age_df["age"],
        bins=[0, 12, 19, 35, 50, 65, 80, 100],
        labels=["Child", "Teen", "Young Adult", "Adult", "Middle Age", "Senior", "Elderly"],
        include_lowest=True,
        right=False,
    )
    counts = age_df["label"].value_counts(sort=False).reset_index()
    counts.columns = ["label", "value"]
    return counts.to_dict(orient="records")


def bmi_category_data(df: pd.DataFrame):
    bmi_df = df.copy()
    bmi_df["label"] = pd.cut(
        bmi_df["bmi"],
        bins=[0, 18.5, 25, 30, 100],
        labels=["Underweight", "Normal", "Overweight", "Obese"],
        include_lowest=True,
        right=False,
    )
    counts = bmi_df["label"].value_counts(sort=False).reset_index()
    counts.columns = ["label", "value"]
    return counts.to_dict(orient="records")


def glucose_category_data(df: pd.DataFrame):
    glucose_df = df.copy()
    glucose_df["label"] = pd.cut(
        glucose_df["blood_glucose"],
        bins=[0, 70, 100, 140, 1000],
        labels=["Low", "Normal", "Prediabetic", "High"],
        include_lowest=True,
        right=False,
    )
    counts = glucose_df["label"].value_counts(sort=False).reset_index()
    counts.columns = ["label", "value"]
    return counts.to_dict(orient="records")


def bp_category_data(df: pd.DataFrame):
    bp_df = df.copy()

    def classify_bp(row):
        if row["systolic_bp"] < 90 or row["diastolic_bp"] < 60:
            return "Low"
        if row["systolic_bp"] < 120 and row["diastolic_bp"] < 80:
            return "Normal"
        if row["systolic_bp"] < 140 or row["diastolic_bp"] < 90:
            return "Elevated"
        return "High"

    bp_df["label"] = bp_df.apply(classify_bp, axis=1)
    counts = bp_df["label"].value_counts().reset_index()
    counts.columns = ["label", "value"]
    return counts.to_dict(orient="records")


def temperature_category_data(df: pd.DataFrame):
    temp_df = df.copy()

    def classify_temperature(value):
        if value < 36.1:
            return "Low"
        if value <= 37.5:
            return "Normal"
        return "High"

    temp_df["label"] = temp_df["temperature"].apply(classify_temperature)
    counts = temp_df["label"].value_counts().reset_index()
    counts.columns = ["label", "value"]
    return counts.to_dict(orient="records")


def oxygen_category_data(df: pd.DataFrame):
    oxygen_df = df.copy()

    def classify_oxygen(value):
        if value < 90:
            return "Critical"
        if value < 95:
            return "Low"
        return "Normal"

    oxygen_df["label"] = oxygen_df["oxygen_saturation"].apply(classify_oxygen)
    counts = oxygen_df["label"].value_counts().reset_index()
    counts.columns = ["label", "value"]
    return counts.to_dict(orient="records")


def numeric_summary_data(df: pd.DataFrame):
    numeric_columns = [
        "age",
        "heart_rate",
        "systolic_bp",
        "diastolic_bp",
        "temperature",
        "respiratory_rate",
        "oxygen_saturation",
        "blood_glucose",
        "bmi",
    ]

    summary = []

    for column in numeric_columns:
        summary.append(
            {
                "metric": column,
                "min": round(float(df[column].min()), 2),
                "max": round(float(df[column].max()), 2),
                "mean": round(float(df[column].mean()), 2),
                "median": round(float(df[column].median()), 2),
            }
        )

    return summary


def correlation_matrix_data(df: pd.DataFrame):
    numeric_columns = [
        "age",
        "heart_rate",
        "systolic_bp",
        "diastolic_bp",
        "temperature",
        "respiratory_rate",
        "oxygen_saturation",
        "blood_glucose",
        "bmi",
    ]

    correlation_df = df[numeric_columns].corr().round(2)
    records = []

    for row_name in correlation_df.index:
        for column_name in correlation_df.columns:
            records.append(
                {
                    "x": row_name,
                    "y": column_name,
                    "value": float(correlation_df.loc[row_name, column_name]),
                }
            )

    return records


def top_patients_data(df: pd.DataFrame):
    top_patients = df["patient_id"].value_counts().reset_index().head(10)
    top_patients.columns = ["patient_id", "visit_count"]
    return top_patients.to_dict(orient="records")


def batch_sizes_data(df: pd.DataFrame):
    batch_sizes = df.groupby("batch_id").size().reset_index(name="record_count")
    return batch_sizes.to_dict(orient="records")


def vitals_by_diagnosis_data(df: pd.DataFrame):
    grouped = (
        df.groupby("diagnosis_name")[["heart_rate", "temperature", "oxygen_saturation", "blood_glucose", "bmi"]]
        .mean()
        .round(2)
        .reset_index()
    )
    return grouped.to_dict(orient="records")


def summary_metrics_data(df: pd.DataFrame):
    latest_recorded_at = df["recorded_at"].max()

    return {
        "total_records": int(len(df)),
        "unique_batches": int(df["batch_id"].nunique()),
        "unique_patients": int(df["patient_id"].nunique()),
        "unique_diagnoses": int(df["diagnosis_name"].nunique()),
        "latest_recorded_at": latest_recorded_at.strftime("%Y-%m-%d %H:%M:%S") if pd.notna(latest_recorded_at) else None,
        "average_age": round(float(df["age"].mean()), 2),
        "average_heart_rate": round(float(df["heart_rate"].mean()), 2),
        "average_bmi": round(float(df["bmi"].mean()), 2),
        "average_blood_glucose": round(float(df["blood_glucose"].mean()), 2),
    }


def build_analytics(df: pd.DataFrame):
    return {
        "fetched_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "table_name": os.getenv("NEON_TABLE_NAME"),
        "summary_metrics": summary_metrics_data(df),
        "distributions": {
            "gender_distribution": count_data(df, "gender"),
            "blood_group_distribution": count_data(df, "blood_group"),
            "marital_status_distribution": count_data(df, "marital_status"),
            "city_distribution": count_data(df, "city"),
            "severity_distribution": count_data(df, "severity"),
            "status_distribution": count_data(df, "status"),
            "recovery_distribution": count_data(df, "disease_recovery_status"),
            "diagnosis_distribution": count_data(df, "diagnosis_name"),
            "age_band_distribution": age_band_data(df),
            "bmi_category_distribution": bmi_category_data(df),
            "glucose_category_distribution": glucose_category_data(df),
            "bp_category_distribution": bp_category_data(df),
            "temperature_category_distribution": temperature_category_data(df),
            "oxygen_category_distribution": oxygen_category_data(df),
        },
        "trends": {
            "diagnosis_monthly_trend": monthly_count_data(df, "diagnosis_date"),
            "recorded_monthly_trend": monthly_count_data(df, "recorded_at"),
            "average_glucose_trend": monthly_average_data(df, "recorded_at", "blood_glucose"),
            "average_bmi_trend": monthly_average_data(df, "recorded_at", "bmi"),
            "average_heart_rate_trend": monthly_average_data(df, "recorded_at", "heart_rate"),
        },
        "comparisons": {
            "diagnosis_by_city": grouped_count_data(df, "city", "diagnosis_name"),
            "diagnosis_by_gender": grouped_count_data(df, "gender", "diagnosis_name"),
            "diagnosis_by_severity": grouped_count_data(df, "severity", "diagnosis_name"),
            "status_by_recovery": grouped_count_data(df, "status", "disease_recovery_status"),
            "city_by_severity": grouped_count_data(df, "city", "severity"),
        },
        "operational": {
            "top_patients_by_visits": top_patients_data(df),
            "batch_sizes": batch_sizes_data(df),
        },
        "clinical": {
            "numeric_summary": numeric_summary_data(df),
            "vitals_by_diagnosis": vitals_by_diagnosis_data(df),
            "correlation_matrix": correlation_matrix_data(df),
        },
    }


def clean_json_data(data):
    if isinstance(data, dict):
        return {key: clean_json_data(value) for key, value in data.items()}

    if isinstance(data, list):
        return [clean_json_data(item) for item in data]

    if isinstance(data, float) and math.isnan(data):
        return None

    return data


@app.get("/")
def home():
    return {"message": "Healthcare analytics backend is running"}


@app.get("/health")
def health():
    df = fetch_latest_data()
    return {
        "status": "healthy",
        "table_name": os.getenv("NEON_TABLE_NAME"),
        "row_count": int(len(df)),
    }


@app.get("/analytics")
def analytics():
    df = fetch_latest_data()
    analytics_data = build_analytics(df)
    return clean_json_data(analytics_data)
