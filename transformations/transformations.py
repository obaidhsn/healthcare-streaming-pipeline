import pandas as pd


# Columns that must have valid values — rows missing any of these are dropped.
# Adjust this list to match your dashboard's essential dimensions.
ESSENTIAL_COLUMNS = ["patient_id", "age", "gender", "city"]


class DataCleaner:
    def __init__(self, essential_columns: list[str] = ESSENTIAL_COLUMNS):
        self.essential_columns = essential_columns

        self.placeholder_values = frozenset(
            ["", "unknown", "n/a", "na", "none", "null", "-", "x", "nan"]
        )

        self.gender_map = {
            "m": "Male",
            "male": "Male",
            "f": "Female",
            "female": "Female",
            "other": "Other",
            "not declared": "Not Declared",
        }

        self.marital_status_map = {
            "single": "Single",
            "married": "Married",
            "divorced": "Divorced",
            "widowed": "Widowed",
            "not declared": "Not Declared",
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
            "recovred": "Recovered",       # typo variant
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

        self.country_map = {
            "pakistan": "Pakistan",
            "pak": "Pakistan",
            "pk": "Pakistan",
        }

        self.diagnosis_name_map = {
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

        # Bidirectional: code → canonical name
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
        self.diagnosis_name_to_code = {v: k for k, v in self.diagnosis_code_to_name.items()}

        # Valid physiological ranges — values outside these are set to NaN.
        # For reporting we do NOT impute; analysts see the gap, not invented data.
        self.numeric_ranges = {
            "age": (1, 150),
            "heart_rate": (40, 140),
            "systolic_bp": (80, 220),
            "diastolic_bp": (40, 130),
            "temperature": (34.0, 42.0),
            "respiratory_rate": (8, 40),
            "oxygen_saturation": (70, 100),
            "blood_glucose": (40, 400),
            "bmi": (10.0, 60.0),
        }

        # Columns stored as integers (no decimals on dashboards)
        self.integer_columns = frozenset(
            ["heart_rate", "systolic_bp", "diastolic_bp",
             "respiratory_rate", "oxygen_saturation", "blood_glucose", "age"]
        )

    # ------------------------------------------------------------------ #
    #  Internal helpers                                                    #
    # ------------------------------------------------------------------ #

    def _nullify_placeholders(self, series: pd.Series) -> pd.Series:
        """Strip whitespace and replace placeholder strings with NA."""
        if series.dtype == "object" or str(series.dtype) == "string":
            series = series.str.strip()
            series = series.where(
                ~series.str.lower().isin(self.placeholder_values), other=pd.NA
            )
        return series

    def _normalise_and_map(
        self,
        series: pd.Series,
        mapping: dict,
        fill_value: str | None = None,
    ) -> pd.Series:
        """Lowercase → map known values → optionally fill remaining NAs."""
        result = series.str.lower().map(mapping)
        if fill_value is not None:
            result = result.fillna(fill_value)
        return result

    # ------------------------------------------------------------------ #
    #  Cleaning stages                                                     #
    # ------------------------------------------------------------------ #

    def basic_cleaning(self, df: pd.DataFrame) -> pd.DataFrame:
        """Deduplicate and nullify placeholder strings across all text columns."""
        df = df.drop_duplicates()
        text_cols = df.select_dtypes(include=["object", "string"]).columns
        df[text_cols] = df[text_cols].apply(self._nullify_placeholders)
        return df

    def clean_ids(self, df: pd.DataFrame) -> pd.DataFrame:
        """Uppercase all ID columns."""
        id_cols = ["batch_id", "patient_id", "diagnosis_id", "vital_id"]
        for col in id_cols:
            if col in df.columns:
                df[col] = df[col].str.strip().str.upper()
        return df

    def clean_names(self, df: pd.DataFrame) -> pd.DataFrame:
        """Title-case name columns; fill missing with 'Not Declared'."""
        for col in ["first_name", "last_name"]:
            if col in df.columns:
                df[col] = df[col].str.title().fillna("Not Declared")
        return df

    def clean_dates(self, df: pd.DataFrame) -> pd.DataFrame:
        """Parse date/timestamp columns into datetime objects for PostgreSQL."""
        if "date_of_birth" in df.columns:
            # Convert to datetime (will be NULL for invalid dates)
            df["date_of_birth"] = pd.to_datetime(df["date_of_birth"], errors="coerce")

        if "diagnosis_date" in df.columns:
            # Convert to datetime (will be NULL for invalid dates)
            df["diagnosis_date"] = pd.to_datetime(df["diagnosis_date"], errors="coerce")

        if "recorded_at" in df.columns:
            # Convert to datetime (will be NULL for invalid dates)
            df["recorded_at"] = pd.to_datetime(df["recorded_at"], errors="coerce")

        return df

    def clean_age(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Compute age from date_of_birth when age is missing or out of range.
        Ensure age is INTEGER type for PostgreSQL SMALLINT column.
        """
        if "age" not in df.columns:
            return df

        df["age"] = pd.to_numeric(df["age"], errors="coerce")
        min_age, max_age = self.numeric_ranges["age"]
        df.loc[df["age"].lt(min_age) | df["age"].gt(max_age), "age"] = pd.NA

        if "date_of_birth" in df.columns:
            dob_str = df["date_of_birth"].replace("Not Declared", pd.NA)
            dob = pd.to_datetime(dob_str, errors="coerce")
            computed = ((pd.Timestamp.now().normalize() - dob).dt.days / 365.25)
            valid_computed = computed.where(computed.between(min_age, max_age))
            # Only fill where age is currently missing
            df["age"] = df["age"].fillna(valid_computed)

        # Convert to PostgreSQL SMALLINT type (null safe)
        df["age"] = df["age"].round().astype("Int64")
        return df

    def clean_categorical(self, df: pd.DataFrame) -> pd.DataFrame:
        """Standardise all categorical columns using lookup maps."""
        col_map_fill = [
            ("gender",               self.gender_map,         "Not Declared"),
            ("marital_status",       self.marital_status_map, "Not Declared"),
            ("city",                 self.city_map,           "Not Declared"),
            ("country",              self.country_map,        "Pakistan"),
            ("severity",             self.severity_map,       "Needs Evaluation"),
        ]
        for col, mapping, fill in col_map_fill:
            if col in df.columns:
                df[col] = self._normalise_and_map(df[col], mapping, fill)

        if "blood_group" in df.columns:
            df["blood_group"] = df["blood_group"].str.upper().fillna("Not Declared")

        if "status" in df.columns:
            df["status"] = self._normalise_and_map(df["status"], self.status_map)

        if "disease_recovery_status" in df.columns:
            df["disease_recovery_status"] = self._normalise_and_map(
                df["disease_recovery_status"], self.recovery_map
            )

        if "status" in df.columns and "disease_recovery_status" in df.columns:
            df = self._cross_fill_status(df)

        return df

    def _cross_fill_status(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Infer missing status / recovery from each other, then default remainder.
        Consolidated here so the logic runs exactly once.
        """
        active_mask    = df["status"] == "Active"
        inactive_mask  = df["status"] == "Inactive"
        recovered_mask = df["disease_recovery_status"] == "Recovered"
        not_rec_mask   = df["disease_recovery_status"] == "Not Recovered"
        status_na      = df["status"].isna()
        recovery_na    = df["disease_recovery_status"].isna()

        # Infer recovery from status
        df.loc[active_mask   & recovery_na, "disease_recovery_status"] = "Not Recovered"
        df.loc[inactive_mask & recovery_na, "disease_recovery_status"] = "Recovered"

        # Infer status from recovery
        df.loc[not_rec_mask & status_na, "status"] = "Active"
        df.loc[recovered_mask & status_na, "status"] = "Inactive"

        # Default any remaining nulls
        df["status"] = df["status"].fillna("Active")
        df.loc[df["status"].eq("Active") & df["disease_recovery_status"].isna(),
               "disease_recovery_status"] = "Not Recovered"
        df.loc[df["status"].eq("Inactive") & df["disease_recovery_status"].isna(),
               "disease_recovery_status"] = "Recovered"

        return df

    def clean_diagnosis(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Normalise diagnosis codes and names, cross-filling from each other.
        Conflicts (code says X but name says Y) are resolved in favour of the code.
        """
        if "diagnosis_code" in df.columns:
            df["diagnosis_code"] = df["diagnosis_code"].str.upper()

        if "diagnosis_name" in df.columns:
            df["diagnosis_name"] = (
                df["diagnosis_name"].str.lower().map(self.diagnosis_name_map)
            )

        if "diagnosis_code" in df.columns and "diagnosis_name" in df.columns:
            # Code → name (code is authoritative; overwrites mismatched names)
            code_derived = df["diagnosis_code"].map(self.diagnosis_code_to_name)
            df["diagnosis_name"] = code_derived.where(
                code_derived.notna(), other=df["diagnosis_name"]
            )

            # Name → code (only when code is missing)
            name_derived = df["diagnosis_name"].map(self.diagnosis_name_to_code)
            df["diagnosis_code"] = df["diagnosis_code"].fillna(name_derived)

            df["diagnosis_code"] = df["diagnosis_code"].fillna("Needs Evaluation")
            df["diagnosis_name"] = df["diagnosis_name"].fillna("Needs Evaluation")

        return df

    def clean_numeric(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Coerce numeric columns to PostgreSQL-compatible types:
        - Integer columns: SMALLINT (Int64 with nulls)
        - Float columns: NUMERIC/FLOAT (kept as float64 for precision)
        
        Out-of-range values are set to NULL (no imputation).
        """
        # Integer vital signs: SMALLINT in PostgreSQL
        int_vitals = ["heart_rate", "systolic_bp", "diastolic_bp", "respiratory_rate", "oxygen_saturation", "blood_glucose"]
        # Float vital signs: NUMERIC in PostgreSQL
        float_vitals = ["temperature", "bmi"]
        
        for col in int_vitals:
            if col not in df.columns:
                continue
            df[col] = pd.to_numeric(df[col], errors="coerce")
            if col in self.numeric_ranges:
                lo, hi = self.numeric_ranges[col]
                df.loc[~df[col].between(lo, hi), col] = pd.NA
            # Convert to Int64 (nullable integer for PostgreSQL SMALLINT)
            df[col] = df[col].round().astype("Int64")

        for col in float_vitals:
            if col not in df.columns:
                continue
            df[col] = pd.to_numeric(df[col], errors="coerce")
            if col in self.numeric_ranges:
                lo, hi = self.numeric_ranges[col]
                df.loc[~df[col].between(lo, hi), col] = pd.NA
            # Keep as float64 for PostgreSQL NUMERIC/FLOAT precision
            df[col] = df[col].astype("float64")

        return df

    def clean_numeric_relationships(self, df: pd.DataFrame) -> pd.DataFrame:
        """Swap systolic/diastolic BP if they appear reversed."""
        if "systolic_bp" not in df.columns or "diastolic_bp" not in df.columns:
            return df

        both_present = df["systolic_bp"].notna() & df["diastolic_bp"].notna()
        swapped = both_present & (df["systolic_bp"] < df["diastolic_bp"])
        if swapped.any():
            df.loc[swapped, ["systolic_bp", "diastolic_bp"]] = (
                df.loc[swapped, ["diastolic_bp", "systolic_bp"]].values
            )
        return df

    def drop_essential_nulls(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Drop rows where any essential column is null or 'Not Declared'.
        Only columns that actually exist in the DataFrame are checked.
        """
        cols_to_check = [c for c in self.essential_columns if c in df.columns]
        if not cols_to_check:
            return df

        before = len(df)
        mask = df[cols_to_check].isin(["Not Declared", "Needs Evaluation"]).any(axis=1)
        df = df[~mask].dropna(subset=cols_to_check)
        dropped = before - len(df)
        if dropped:
            print(f"[DataCleaner] Dropped {dropped} rows missing essential fields: {cols_to_check}")
        return df

    # ------------------------------------------------------------------ #
    #  Public entry point                                                  #
    # ------------------------------------------------------------------ #

    def process(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Execute full transformation pipeline ensuring PostgreSQL schema compatibility.
        """
        df = df.copy()
        df = self.basic_cleaning(df)
        df = self.clean_ids(df)
        df = self.clean_names(df)
        df = self.clean_dates(df)  # Must run before clean_age (age derives from DOB)
        df = self.clean_age(df)
        df = self.clean_categorical(df)
        df = self.clean_diagnosis(df)
        df = self.clean_numeric(df)
        df = self.clean_numeric_relationships(df)
        
        # Ensure all string columns are string type for VARCHAR compatibility
        string_cols = df.select_dtypes(include=["object"]).columns
        for col in string_cols:
            df[col] = df[col].astype("string")
        
        df = df.reset_index(drop=True)
        return df


def clean_healthcare_data(
    df: pd.DataFrame,
    essential_columns: list[str] = ESSENTIAL_COLUMNS,
) -> pd.DataFrame:
    """Convenience wrapper. Pass essential_columns to customise drop behaviour."""
    return DataCleaner(essential_columns=essential_columns).process(df)