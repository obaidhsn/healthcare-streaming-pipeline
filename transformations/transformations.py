import pandas as pd

class DataCleaner:
    def __init__(self):
        pass

    def basic_cleaning(self, df) -> pd.DataFrame:
        df = df.drop_duplicates()
        df = df.dropna(subset=["patient_id", "first_name"])
        return df

    def clean_numeric(self, df) -> pd.DataFrame:
        if "heart_rate" in df.columns:
            df["heart_rate"] = pd.to_numeric(df["heart_rate"], errors="coerce")
            df = df[(df["heart_rate"] >= 40) & (df["heart_rate"] <= 180)]

        if "bmi" in df.columns:
            df["bmi"] = pd.to_numeric(df["bmi"], errors="coerce")
            df = df[(df["bmi"] > 10) & (df["bmi"] < 60)]

        return df

    def clean_categorical(self, df) -> pd.DataFrame:
        if "gender" in df.columns:
            df["gender"] = df["gender"].astype(str).str.strip().str.capitalize()
            df["gender"] = df["gender"].replace({"M": "Male", "F": "Female"})
            df["gender"] = df["gender"].where(
                df["gender"].isin(["Male", "Female", "Other"]), "Other"
            )

        return df

    def process(self, df: pd.DataFrame) -> pd.DataFrame:

        df = self.basic_cleaning(df)
        df = self.clean_numeric(df)
        df = self.clean_categorical(df)

        return df


if __name__ == "__main__":
    cleaner = DataCleaner()
    df = pd.DataFrame({
        "patient_id": [1, 2, 2, None],
        "first_name": ["Alice", "Bob", "Bob", "Charlie"],
        "heart_rate": ["70", "85", "85", "200"],
        "gender": ["M", "F", "F", "Unknown"],
        "bmi": ["22.5", "27.8", "27.8", "15.0"]
    })
    cleaner.process(df)