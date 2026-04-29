import pandas as pd
from typing import Dict, List


class DataCleaner:
    def __init__(self):
        self.placeholder_values = {
            "", "unknown", "n/a", "na", "none", "null", "-", "x", "nan"
        }

        # 🔹 Mapping dictionaries grouped together
        self.mappings: Dict[str, Dict[str, str]] = {
            "gender": {
                "m": "Male", "male": "Male",
                "f": "Female", "female": "Female",
                "other": "Other", "not declared": "Not declared",
            },
            "marital_status": {
                "single": "Single", "married": "Married",
                "divorced": "Divorced", "widowed": "Widowed",
                "not declared": "Not declared",
            },
            "severity": {
                "low": "Low", "medium": "Medium", "high": "High",
                "mild": "Low", "moderate": "Medium", "severe": "High",
            },
            "status": {
                "active": "Active", "inactive": "Inactive",
                "under treatment": "Active",
            },
            "recovery": {
                "recovered": "Recovered",
                "recovred": "Recovered",
                "not recovered": "Not Recovered",
                "not_recovered": "Not Recovered",
            },
            "city": {
                "karachi": "Karachi", "lahore": "Lahore", "lahor": "Lahore",
                "islamabad": "Islamabad", "islambad": "Islamabad",
                "rawalpindi": "Rawalpindi", "rawal pindi": "Rawalpindi",
                "faisalabad": "Faisalabad", "multan": "Multan",
                "peshawar": "Peshawar", "peshwer": "Peshawar",
                "quetta": "Quetta", "sialkot": "Sialkot",
                "gujranwala": "Gujranwala",
                "hyderabad": "Hyderabad", "hydrabad": "Hyderabad",
            },
        }

        self.numeric_columns = [
            "heart_rate", "systolic_bp", "diastolic_bp",
            "temperature", "respiratory_rate",
            "oxygen_saturation", "blood_glucose", "bmi",
        ]

    # ----------------------------
    # Generic Helpers
    # ----------------------------
    def _clean_text(self, series: pd.Series) -> pd.Series:
        series = series.astype(str).str.strip()
        return series.mask(series.str.lower().isin(self.placeholder_values))

    def _apply_mapping(self, df: pd.DataFrame, column: str):
        if column in df.columns:
            df[column] = df[column].astype(str).str.lower()
            df[column] = df[column].replace(self.mappings.get(column, {}))

    def _fill_random(self, series: pd.Series) -> pd.Series:
        non_null = series.dropna()
        if not non_null.empty:
            series.loc[series.isna()] = non_null.sample(
                n=series.isna().sum(), replace=True
            ).values
        return series

    def _format_document(self, df: pd.DataFrame, columns: List[str], func):
        for col in columns:
            if col in df.columns:
                df[col] = df[col].apply(func)

    # ----------------------------
    # Cleaning Steps
    # ----------------------------
    def basic_cleaning(self, df: pd.DataFrame) -> pd.DataFrame:
        df = df.copy().drop_duplicates()

        for col in df.select_dtypes(include=["object", "string"]).columns:
            df[col] = self._clean_text(df[col])

        return df

    def clean_ids(self, df: pd.DataFrame) -> pd.DataFrame:
        self._format_document(
            df,
            ["batch_id", "patient_id", "diagnosis_id", "vital_id"],
            lambda x: x.strip().upper() if isinstance(x, str) else x,
        )
        return df

    def clean_names(self, df: pd.DataFrame) -> pd.DataFrame:
        self._format_document(
            df,
            ["first_name", "last_name"],
            lambda x: x.title() if isinstance(x, str) else x,
        )

        for col in ["first_name", "last_name"]:
            if col in df.columns:
                df[col] = df[col].fillna("Not declared")

        return df

    def clean_dates(self, df: pd.DataFrame) -> pd.DataFrame:
        if "date_of_birth" in df.columns:
            df["date_of_birth"] = pd.to_datetime(
                df["date_of_birth"], errors="coerce"
            ).dt.strftime("%Y-%m-%d").fillna("Not declared")

        if "diagnosis_date" in df.columns:
            df["diagnosis_date"] = pd.to_datetime(
                df["diagnosis_date"], errors="coerce"
            ).dt.strftime("%Y-%m-%d")

        if "recorded_at" in df.columns:
            df["recorded_at"] = pd.to_datetime(
                df["recorded_at"], errors="coerce"
            ).dt.strftime("%Y-%m-%dT%H:%M:%S")

            df["recorded_at"] = self._fill_random(df["recorded_at"])

        return df

    def clean_numeric(self, df: pd.DataFrame) -> pd.DataFrame:
        for col in self.numeric_columns:
            if col in df.columns:
                df[col] = pd.to_numeric(df[col], errors="coerce")
                mean_val = df[col].mean()
                if pd.notna(mean_val):
                    df[col] = df[col].fillna(int(mean_val))
        return df

    def clean_categorical(self, df: pd.DataFrame) -> pd.DataFrame:
        for column in self.mappings.keys():
            self._apply_mapping(df, column)

        # Defaults
        if "country" in df.columns:
            df["country"] = df["country"].fillna("Pakistan")

        if "severity" in df.columns:
            df["severity"] = df["severity"].fillna("Need Doctor Evaluation")

        return df

    # ----------------------------
    # Pipeline
    # ----------------------------
    def process(self, df: pd.DataFrame) -> pd.DataFrame:
        return (
            df.pipe(self.basic_cleaning)
              .pipe(self.clean_ids)
              .pipe(self.clean_names)
              .pipe(self.clean_dates)
              .pipe(self.clean_categorical)
              .pipe(self.clean_numeric)
        )


# ----------------------------
# Public function
# ----------------------------
def clean_healthcare_data(df: pd.DataFrame) -> pd.DataFrame:
    return DataCleaner().process(df)