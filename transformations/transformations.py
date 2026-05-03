import pandas as pd


class DataCleaner:
    def __init__(self):
        self.placeholder_values = ["", "unknown", "n/a", "na", "none", "null", "-", "x", "nan"]

        self.gender_map = {
            "m": "Male",
            "male": "Male",
            "f": "Female",
            "female": "Female",
            "other": "Other",
            "not declared": "Not declared",
        }

        self.marital_status_map = {
            "single": "Single",
            "married": "Married",
            "divorced": "Divorced",
            "widowed": "Widowed",
            "not declared": "Not declared",
        }

        self.severity_map = {
            "low": "Low",
            "medium": "Medium",
            "high": "High",
            "mild": "Low",
            "moderate": "Medium",
            "severe": "High",
        }

        self.status_map = {
            "active": "Active",
            "inactive": "Inactive",
            "under treatment": "Active",
        }

        self.recovery_map = {
            "recovered": "Recovered",
            "recovred": "Recovered",
            "not recovered": "Not Recovered",
            "not_recovered": "Not Recovered",
        }

        self.city_map = {
            "karachi": "Karachi",
            "lahore": "Lahore",
            "lahor": "Lahore",
            "islamabad": "Islamabad",
            "islambad": "Islamabad",
            "rawalpindi": "Rawalpindi",
            "rawal pindi": "Rawalpindi",
            "faisalabad": "Faisalabad",
            "multan": "Multan",
            "peshawar": "Peshawar",
            "peshwer": "Peshawar",
            "quetta": "Quetta",
            "sialkot": "Sialkot",
            "gujranwala": "Gujranwala",
            "hyderabad": "Hyderabad",
            "hydrabad": "Hyderabad",
        }

        self.diagnosis_name_to_name = {
            "type 2 diabetes": "Type 2 Diabetes",
            "diabetes": "Type 2 Diabetes",
            "diabtes": "Type 2 Diabetes",
            "type 2 diabetes mellitus": "Type 2 Diabetes",
            "type ii diabetes": "Type 2 Diabetes",
            "hypertension": "Hypertension",
            "hypertention": "Hypertension",
            "asthma": "Asthma",
            "hyperlipidemia": "Hyperlipidemia",
            "gerd": "GERD",
            "gastroesophageal reflux disease (gerd)": "GERD",
            "gerd disease": "GERD",
            "back pain": "Back Pain",
            "chronic kidney disease": "Chronic Kidney Disease",
            "chronic kidney disease (ckd)": "Chronic Kidney Disease",
            "ckd": "Chronic Kidney Disease",
            "coronary artery disease": "Coronary Artery Disease",
            "copd": "COPD",
            "osteoarthritis": "Osteoarthritis",
            "hypothyroidism": "Hypothyroidism",
            "anemia": "Anemia",
        }

        self.diagnosis_code_to_name = {
            "E11": "Type 2 Diabetes",
            "I10": "Hypertension",
            "J45": "Asthma",
            "E78": "Hyperlipidemia",
            "K21": "GERD",
            "M54": "Back Pain",
            "N18": "Chronic Kidney Disease",
            "I25": "Coronary Artery Disease",
            "J44": "COPD",
            "M19": "Osteoarthritis",
            "E03": "Hypothyroidism",
            "D64": "Anemia",
        }

        self.numeric_columns = [
            "heart_rate",
            "systolic_bp",
            "diastolic_bp",
            "temperature",
            "respiratory_rate",
            "oxygen_saturation",
            "blood_glucose",
            "bmi",
        ]
        self.marital_status_fill_values = ["Single", "Married", "Divorced", "Widowed"]

    def _strip_and_nullify_text(self, series: pd.Series) -> pd.Series:
        series = series.apply(lambda x: x.strip() if isinstance(x, str) else x)
        series = series.apply(
            lambda x: pd.NA if isinstance(x, str) and x.strip().lower() in self.placeholder_values else x
        )
        return series

    def _fill_random_from_existing(self, series: pd.Series) -> pd.Series:
        available_values = series.dropna()

        if available_values.empty:
            return series

        missing_count = series.isna().sum()

        if missing_count > 0:
            series.loc[series.isna()] = available_values.sample(n=missing_count, replace=True).values

        return series

    def basic_cleaning(self, df) -> pd.DataFrame:
        df = df.copy()
        df = df.drop_duplicates()

        for column in df.columns:
            if df[column].dtype == "object" or str(df[column].dtype) == "string":
                df[column] = self._strip_and_nullify_text(df[column])

        return df

    def clean_ids(self, df) -> pd.DataFrame:
        for column in ["batch_id", "patient_id", "diagnosis_id", "vital_id"]:
            if column in df.columns:
                df[column] = df[column].apply(
                    lambda x: x.strip().upper() if isinstance(x, str) else x
                )

        return df

    def clean_names(self, df) -> pd.DataFrame:
        for column in ["first_name", "last_name"]:
            if column in df.columns:
                df[column] = df[column].apply(
                    lambda x: x.title() if isinstance(x, str) else x
                )
                df[column] = df[column].fillna("Not declared")

        return df

    def clean_dates(self, df) -> pd.DataFrame:
        if "date_of_birth" in df.columns:
            parsed_dates = pd.to_datetime(df["date_of_birth"], errors="coerce")
            df["date_of_birth"] = parsed_dates.dt.strftime("%Y-%m-%d")
            df["date_of_birth"] = df["date_of_birth"].fillna("Not declared")

        if "diagnosis_date" in df.columns:
            parsed_dates = pd.to_datetime(df["diagnosis_date"], errors="coerce")
            df["diagnosis_date"] = parsed_dates.dt.strftime("%Y-%m-%d")

        if "recorded_at" in df.columns:
            parsed_timestamps = pd.to_datetime(df["recorded_at"], errors="coerce")
            df["recorded_at"] = parsed_timestamps.dt.strftime("%Y-%m-%dT%H:%M:%S")
            df["recorded_at"] = self._fill_random_from_existing(df["recorded_at"])

        return df

    def clean_age(self, df) -> pd.DataFrame:
        if "age" in df.columns:
            df["age"] = pd.to_numeric(df["age"], errors="coerce")
            df["age"] = df["age"].fillna("Not declared")

        return df

    def clean_categorical(self, df) -> pd.DataFrame:
        if "gender" in df.columns:
            df["gender"] = df["gender"].apply(
                lambda x: x.lower() if isinstance(x, str) else x
            )
            df["gender"] = df["gender"].replace(self.gender_map)
            df["gender"] = df["gender"].fillna("Not declared")

        if "blood_group" in df.columns:
            df["blood_group"] = df["blood_group"].apply(
                lambda x: x.upper() if isinstance(x, str) else x
            )
            df["blood_group"] = df["blood_group"].fillna("Not declared")

        if "marital_status" not in df.columns:
            df["marital_status"] = pd.Series(self.marital_status_fill_values).sample(
                n=len(df),
                replace=True,
            ).values

        if "marital_status" in df.columns:
            df["marital_status"] = df["marital_status"].apply(
                lambda x: x.lower() if isinstance(x, str) else x
            )
            df["marital_status"] = df["marital_status"].replace(self.marital_status_map)
            missing_marital_status = df["marital_status"].isna()
            if missing_marital_status.any():
                df.loc[missing_marital_status, "marital_status"] = pd.Series(
                    self.marital_status_fill_values
                ).sample(
                    n=missing_marital_status.sum(),
                    replace=True,
                ).values

        if "city" in df.columns:
            df["city"] = df["city"].apply(
                lambda x: x.lower() if isinstance(x, str) else x
            )
            df["city"] = df["city"].replace(self.city_map)
            df["city"] = df["city"].fillna("Not declared")

        if "country" in df.columns:
            df["country"] = df["country"].apply(
                lambda x: x.lower() if isinstance(x, str) else x
            )
            df["country"] = df["country"].replace(
                {
                    "pakistan": "Pakistan",
                    "pak": "Pakistan",
                    "pk": "Pakistan",
                }
            )
            df["country"] = df["country"].fillna("Pakistan")

        if "severity" in df.columns:
            df["severity"] = df["severity"].apply(
                lambda x: x.lower() if isinstance(x, str) else x
            )
            df["severity"] = df["severity"].replace(self.severity_map)
            df["severity"] = df["severity"].fillna("Need Doctor Evaluation")

        if "status" in df.columns:
            df["status"] = df["status"].apply(
                lambda x: x.lower() if isinstance(x, str) else x
            )
            df["status"] = df["status"].replace(self.status_map)

        if "disease_recovery_status" in df.columns:
            df["disease_recovery_status"] = df["disease_recovery_status"].apply(
                lambda x: x.lower() if isinstance(x, str) else x
            )
            df["disease_recovery_status"] = df["disease_recovery_status"].replace(self.recovery_map)

        if "status" in df.columns and "disease_recovery_status" in df.columns:
            df.loc[
                (df["status"] == "Active") & (df["disease_recovery_status"].isna()),
                "disease_recovery_status",
            ] = "Not Recovered"

            df.loc[
                (df["status"] == "Inactive") & (df["disease_recovery_status"].isna()),
                "disease_recovery_status",
            ] = "Recovered"

            df.loc[
                (df["disease_recovery_status"] == "Not Recovered") & (df["status"].isna()),
                "status",
            ] = "Active"

            df.loc[
                (df["disease_recovery_status"] == "Recovered") & (df["status"].isna()),
                "status",
            ] = "Inactive"

            df["status"] = df["status"].fillna("Active")

            df.loc[
                (df["status"] == "Active") & (df["disease_recovery_status"].isna()),
                "disease_recovery_status",
            ] = "Not Recovered"

            df.loc[
                (df["status"] == "Inactive") & (df["disease_recovery_status"].isna()),
                "disease_recovery_status",
            ] = "Recovered"

        return df

    def clean_diagnosis(self, df) -> pd.DataFrame:
        if "diagnosis_code" in df.columns:
            df["diagnosis_code"] = df["diagnosis_code"].apply(
                lambda x: x.upper() if isinstance(x, str) else x
            )

        if "diagnosis_name" in df.columns:
            df["diagnosis_name"] = df["diagnosis_name"].apply(
                lambda x: x.lower() if isinstance(x, str) else x
            )
            df["diagnosis_name"] = df["diagnosis_name"].replace(self.diagnosis_name_to_name)

        if "diagnosis_code" in df.columns and "diagnosis_name" in df.columns:
            for code, name in self.diagnosis_code_to_name.items():
                df.loc[
                    (df["diagnosis_code"] == code) & (df["diagnosis_name"].isna()),
                    "diagnosis_name",
                ] = name

            name_to_code = {name: code for code, name in self.diagnosis_code_to_name.items()}
            for name, code in name_to_code.items():
                df.loc[
                    (df["diagnosis_name"] == name) & (df["diagnosis_code"].isna()),
                    "diagnosis_code",
                ] = code

            df["diagnosis_code"] = df["diagnosis_code"].fillna("Need Doctor Evaluation")
            df["diagnosis_name"] = df["diagnosis_name"].fillna("Need Doctor Evaluation")

        return df

    def clean_numeric(self, df) -> pd.DataFrame:
        for column in self.numeric_columns:
            if column in df.columns:
                df[column] = pd.to_numeric(df[column], errors="coerce")
                mean_value = df[column].mean()

                if pd.notna(mean_value):
                    df[column] = df[column].fillna(int(mean_value))

        return df

    def process(self, df: pd.DataFrame) -> pd.DataFrame:
        df = self.basic_cleaning(df)
        df = self.clean_ids(df)
        df = self.clean_names(df)
        df = self.clean_dates(df)
        df = self.clean_age(df)
        df = self.clean_categorical(df)
        df = self.clean_diagnosis(df)
        df = self.clean_numeric(df)
        return df


def clean_healthcare_data(df: pd.DataFrame) -> pd.DataFrame:
    cleaner = DataCleaner()
    return cleaner.process(df)
