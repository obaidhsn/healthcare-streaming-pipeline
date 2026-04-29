from datetime import datetime
import math
from typing import Dict, Any, List

import pandas as pd
from fastapi import FastAPI
from sqlalchemy import create_engine

from config import Config


app = FastAPI(title="Healthcare Analytics API")


# ----------------------------
# Database Layer
# ----------------------------
class DataRepository:
    def __init__(self):
        self.engine = create_engine(Config.NEON_DB_URL)

    def fetch_data(self) -> pd.DataFrame:
        df = pd.read_sql(f"SELECT * FROM {Config.NEON_TABLE_NAME}", self.engine)

        # Normalize types
        date_cols = ["date_of_birth", "diagnosis_date", "recorded_at"]
        for col in date_cols:
            df[col] = pd.to_datetime(df[col], errors="coerce")

        numeric_cols = AnalyticsService.NUMERIC_COLUMNS
        for col in numeric_cols:
            df[col] = pd.to_numeric(df[col], errors="coerce")

        return df


# ----------------------------
# Analytics Service
# ----------------------------
class AnalyticsService:
    NUMERIC_COLUMNS = [
        "age", "heart_rate", "systolic_bp", "diastolic_bp",
        "temperature", "respiratory_rate",
        "oxygen_saturation", "blood_glucose", "bmi",
    ]

    def __init__(self, df: pd.DataFrame):
        self.df = df

    # ---------- Generic helpers ----------
    def _count(self, column: str) -> List[Dict]:
        counts = self.df[column].value_counts().reset_index()
        counts.columns = ["label", "value"]
        return counts.to_dict("records")

    def _group_count(self, col1: str, col2: str):
        grouped = self.df.groupby([col1, col2]).size().reset_index(name="value")
        grouped.columns = ["x", "y", "value"]
        return grouped.to_dict("records")

    def _monthly(self, col: str, agg=None):
        temp = self.df.copy()
        temp["label"] = temp[col].dt.to_period("M").astype(str)

        if agg:
            temp = temp.groupby("label")[agg].mean().round(2)
        else:
            temp = temp.groupby("label").size()

        return temp.reset_index(name="value").to_dict("records")

    # ---------- Distributions ----------
    def distributions(self):
        return {
            "gender": self._count("gender"),
            "blood_group": self._count("blood_group"),
            "city": self._count("city"),
        }

    # ---------- Trends ----------
    def trends(self):
        return {
            "diagnosis": self._monthly("diagnosis_date"),
            "glucose": self._monthly("recorded_at", "blood_glucose"),
        }

    # ---------- Summary ----------
    def summary(self):
        return {
            "total_records": int(len(self.df)),
            "unique_patients": int(self.df["patient_id"].nunique()),
            "avg_age": round(float(self.df["age"].mean()), 2),
        }

    # ---------- Full ----------
    def build(self):
        return {
            "fetched_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "summary": self.summary(),
            "distributions": self.distributions(),
            "trends": self.trends(),
        }


# ----------------------------
# Utility
# ----------------------------
def clean_json(data):
    if isinstance(data, dict):
        return {k: clean_json(v) for k, v in data.items()}
    if isinstance(data, list):
        return [clean_json(v) for v in data]
    if isinstance(data, float) and math.isnan(data):
        return None
    return data


# ----------------------------
# API Layer
# ----------------------------
repo = DataRepository()


@app.get("/")
def home():
    return {"message": "Healthcare analytics backend is running"}


@app.get("/health")
def health():
    df = repo.fetch_data()
    return {
        "status": "healthy",
        "rows": len(df),
    }


@app.get("/analytics")
def analytics():
    df = repo.fetch_data()
    service = AnalyticsService(df)

    return clean_json(service.build())