import io
import logging
from contextlib import redirect_stderr, redirect_stdout
import pandas as pd
from pathlib import Path
from typing import Any, Dict, List
import great_expectations as gx


def build_batch_from_dataframe(df: pd.DataFrame, source_name: str, asset_name: str, batch_name: str):
    context = gx.get_context()
    data_source = context.data_sources.add_pandas(name=source_name)
    data_asset = data_source.add_dataframe_asset(name=asset_name)
    batch_definition = data_asset.add_batch_definition_whole_dataframe(batch_name)
    batch = batch_definition.get_batch(batch_parameters={"dataframe": df})
    return batch


def summarize_single_expectation_result(result_dict: Dict[str, Any]) -> Dict[str, Any]:
    config = result_dict.get("expectation_config", {})
    result = result_dict.get("result", {})
    kwargs = config.get("kwargs", {})

    return {
        "expectation_type": config.get("type") or config.get("expectation_type", "unknown"),
        "column": kwargs.get("column"),
        "success": result_dict.get("success"),
        "unexpected_count": result.get("unexpected_count"),
        "unexpected_percent": result.get("unexpected_percent"),
        "partial_unexpected_list": result.get("partial_unexpected_list", []),
    }


class DataValidator:
    def __init__(self):
        logging.getLogger("great_expectations").setLevel(logging.ERROR)

        self.required_columns = [
            "batch_id",
            "patient_id",
            "first_name",
            "last_name",
            "gender",
            "date_of_birth",
            "age",
            "blood_group",
            "marital_status",
            "city",
            "country",
            "diagnosis_id",
            "diagnosis_code",
            "diagnosis_name",
            "diagnosis_date",
            "severity",
            "status",
            "disease_recovery_status",
            "vital_id",
            "recorded_at",
            "heart_rate",
            "systolic_bp",
            "diastolic_bp",
            "temperature",
            "respiratory_rate",
            "oxygen_saturation",
            "blood_glucose",
            "bmi",
        ]

        self.required_key_columns = [
            "batch_id",
            "patient_id",
            "diagnosis_id",
            "vital_id",
        ]

        self.valid_genders = ["Male", "Female", "Other", "Not declared"]
        self.valid_blood_groups = ["A+", "A-", "B+", "B-", "O+", "O-", "AB+", "AB-", "Not declared"]
        self.valid_marital_status = ["Single", "Married", "Divorced", "Widowed", "Not declared"]
        self.valid_cities = [
            "Karachi",
            "Lahore",
            "Islamabad",
            "Rawalpindi",
            "Faisalabad",
            "Multan",
            "Peshawar",
            "Quetta",
            "Sialkot",
            "Gujranwala",
            "Hyderabad",
            "Not declared",
        ]
        self.valid_country = ["Pakistan"]
        self.valid_severity = ["Low", "Medium", "High", "Need Doctor Evaluation"]
        self.valid_status = ["Active", "Inactive"]
        self.valid_recovery_status = ["Recovered", "Not Recovered"]

        self.valid_diagnosis_map = {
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
        self.valid_name_regex = r"^(Not declared|[A-Z][a-z]*(?: [A-Z][a-z]*)*)$"
        self.string_columns = [
            "batch_id",
            "patient_id",
            "first_name",
            "last_name",
            "gender",
            "blood_group",
            "marital_status",
            "city",
            "country",
            "diagnosis_id",
            "diagnosis_code",
            "diagnosis_name",
            "severity",
            "status",
            "disease_recovery_status",
            "vital_id",
        ]
        self.integer_like_columns = [
            "age",
            "heart_rate",
            "systolic_bp",
            "diastolic_bp",
            "respiratory_rate",
            "oxygen_saturation",
            "blood_glucose",
        ]
        self.float_like_columns = [
            "temperature",
            "bmi",
        ]
        self.date_columns = [
            "diagnosis_date",
            "recorded_at",
        ]

    def build_type_summary(self, df: pd.DataFrame, column: str, expectation_type: str, invalid_condition: pd.Series) -> Dict[str, Any]:
        unexpected_values = df.loc[invalid_condition, column].astype(str).head(10).tolist()
        unexpected_count = int(invalid_condition.sum())
        unexpected_percent = round((unexpected_count / len(df)) * 100, 2) if len(df) > 0 else 0.0

        return {
            "expectation_type": expectation_type,
            "column": column,
            "success": unexpected_count == 0,
            "unexpected_count": unexpected_count,
            "unexpected_percent": unexpected_percent,
            "partial_unexpected_list": unexpected_values,
        }

    def build_custom_type_summaries(self, df: pd.DataFrame) -> List[Dict[str, Any]]:
        summaries: List[Dict[str, Any]] = []

        for column in self.string_columns:
            if column not in df.columns:
                continue
            invalid_condition = df[column].notna() & ~df[column].apply(lambda value: isinstance(value, str))
            summaries.append(
                self.build_type_summary(df, column, "expect_column_values_to_be_string", invalid_condition)
            )

        for column in self.integer_like_columns:
            if column not in df.columns:
                continue
            values = df[column].astype(str)
            numeric = pd.to_numeric(df[column], errors="coerce")
            invalid_condition = (
                df[column].notna()
                & (numeric.isna() | ~values.str.match(r"^-?\d+(?:\.0+)?$", na=False))
            )
            summaries.append(
                self.build_type_summary(df, column, "expect_column_values_to_be_integer_like", invalid_condition)
            )

        for column in self.float_like_columns:
            if column not in df.columns:
                continue
            values = df[column].astype(str)
            numeric = pd.to_numeric(df[column], errors="coerce")
            invalid_condition = (
                df[column].notna()
                & (numeric.isna() | ~values.str.match(r"^-?\d+\.\d+$", na=False))
            )
            summaries.append(
                self.build_type_summary(df, column, "expect_column_values_to_be_float_like", invalid_condition)
            )

        for column in self.date_columns:
            if column not in df.columns:
                continue
            parsed_dates = pd.to_datetime(df[column], errors="coerce")
            invalid_condition = df[column].notna() & parsed_dates.isna()
            summaries.append(
                self.build_type_summary(df, column, "expect_column_values_to_be_date", invalid_condition)
            )

        return summaries

    def build_expectations(self) -> List[Any]:
        expectations: List[Any] = []

        for column in self.required_columns:
            expectations.append(
                gx.expectations.ExpectColumnToExist(column=column, severity="critical")
            )
            expectations.append(
                gx.expectations.ExpectColumnValuesToNotBeNull(
                    column=column,
                    mostly=1.0,
                    severity="critical",
                )
            )

        expectations.extend(
            [
                gx.expectations.ExpectTableRowCountToBeBetween(min_value=1, severity="critical"),

                gx.expectations.ExpectColumnValuesToMatchRegex(column="batch_id", regex=r"^BATCH-\d{6}$", severity="critical"),
                gx.expectations.ExpectColumnValuesToMatchRegex(column="patient_id", regex=r"^PAT-\d{6}$", severity="critical"),
                gx.expectations.ExpectColumnValuesToMatchRegex(column="diagnosis_id", regex=r"^DIAG-\d{6}$", severity="critical"),
                gx.expectations.ExpectColumnValuesToMatchRegex(column="vital_id", regex=r"^VITAL-\d{6}$", severity="critical"),

                gx.expectations.ExpectColumnValuesToBeInSet(
                    column="gender",
                    value_set=["Male", "Female", "Other", "Not declared"],
                    mostly=0.7,
                    severity="warning",
                ),
                gx.expectations.ExpectColumnValuesToMatchRegex(
                    column="first_name",
                    regex=self.valid_name_regex,
                    mostly=0.7,
                    severity="warning",
                ),
                gx.expectations.ExpectColumnValuesToMatchRegex(
                    column="last_name",
                    regex=self.valid_name_regex,
                    mostly=0.7,
                    severity="warning",
                ),
                gx.expectations.ExpectColumnValuesToBeInSet(
                    column="blood_group",
                    value_set=["A+", "A-", "B+", "B-", "O+", "O-", "AB+", "AB-", "Not declared"],
                    mostly=0.7,
                    severity="warning",
                ),
                gx.expectations.ExpectColumnValuesToBeInSet(
                    column="marital_status",
                    value_set=["Single", "Married", "Divorced", "Widowed", "Not declared"],
                    mostly=0.7,
                    severity="warning",
                ),
                gx.expectations.ExpectColumnValuesToBeInSet(
                    column="city",
                    value_set=[
                        "Karachi",
                        "Lahore",
                        "Islamabad",
                        "Rawalpindi",
                        "Faisalabad",
                        "Multan",
                        "Peshawar",
                        "Quetta",
                        "Sialkot",
                        "Gujranwala",
                        "Hyderabad",
                        "Not declared",
                    ],
                    mostly=0.7,
                    severity="warning",
                ),
                gx.expectations.ExpectColumnValuesToBeInSet(
                    column="country",
                    value_set=["Pakistan"],
                    mostly=0.7,
                    severity="warning",
                ),
                gx.expectations.ExpectColumnValuesToBeInSet(
                    column="severity",
                    value_set=["Low", "Medium", "High", "Need Doctor Evaluation"],
                    mostly=0.7,
                    severity="warning",
                ),
                gx.expectations.ExpectColumnValuesToBeInSet(
                    column="status",
                    value_set=["Active", "Inactive"],
                    mostly=0.7,
                    severity="warning",
                ),
                gx.expectations.ExpectColumnValuesToBeInSet(
                    column="disease_recovery_status",
                    value_set=["Recovered", "Not Recovered"],
                    mostly=0.7,
                    severity="warning",
                ),
                gx.expectations.ExpectColumnValuesToBeInSet(
                    column="diagnosis_code",
                    value_set=["E11", "I10", "J45", "E78", "K21", "M54", "N18", "I25", "J44", "M19", "E03", "D64"],
                    mostly=0.7,
                    severity="warning",
                ),

                gx.expectations.ExpectColumnValuesToMatchRegex(column="date_of_birth", regex=r"^(\d{4}-\d{2}-\d{2}|Not declared)$", mostly=0.7, severity="warning"),
                gx.expectations.ExpectColumnValuesToMatchRegex(column="diagnosis_date", regex=r"^\d{4}-\d{2}-\d{2}$", mostly=0.7, severity="warning"),
                gx.expectations.ExpectColumnValuesToMatchRegex(column="recorded_at", regex=r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}$", mostly=0.7, severity="warning"),

                gx.expectations.ExpectColumnValuesToBeBetween(column="age", min_value=1, max_value=100, mostly=0.7, severity="warning"),
                gx.expectations.ExpectColumnValuesToBeBetween(column="heart_rate", min_value=40, max_value=140, mostly=0.7, severity="warning"),
                gx.expectations.ExpectColumnValuesToBeBetween(column="systolic_bp", min_value=80, max_value=220, mostly=0.7, severity="warning"),
                gx.expectations.ExpectColumnValuesToBeBetween(column="diastolic_bp", min_value=40, max_value=130, mostly=0.7, severity="warning"),
                gx.expectations.ExpectColumnValuesToBeBetween(column="temperature", min_value=34, max_value=42, mostly=0.7, severity="warning"),
                gx.expectations.ExpectColumnValuesToBeBetween(column="respiratory_rate", min_value=8, max_value=40, mostly=0.7, severity="warning"),
                gx.expectations.ExpectColumnValuesToBeBetween(column="oxygen_saturation", min_value=70, max_value=100, mostly=0.7, severity="warning"),
                gx.expectations.ExpectColumnValuesToBeBetween(column="blood_glucose", min_value=40, max_value=400, mostly=0.7, severity="warning"),
                gx.expectations.ExpectColumnValuesToBeBetween(column="bmi", min_value=10, max_value=60, mostly=0.7, severity="warning"),
            ]
        )

        return expectations

    def validate(self, df: pd.DataFrame, batch_id: str) -> pd.DataFrame:
        validation_df = df.copy()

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
            if column in validation_df.columns:
                validation_df[column] = pd.to_numeric(validation_df[column], errors="coerce")

        source_name = f"after_source_{batch_id}"
        asset_name = f"after_asset_{batch_id}"
        batch_name = f"after_batch_{batch_id}"

        batch = build_batch_from_dataframe(validation_df, source_name, asset_name, batch_name)
        expectations = self.build_expectations()

        summaries: List[Dict[str, Any]] = []

        for expectation in expectations:
            with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
                try:
                    result = batch.validate(expectation)
                except Exception as exc:
                    config = expectation.to_json_dict().get("kwargs", {})
                    col = config.get("column", "unknown")
                    summaries.append({
                        "expectation_type": expectation.to_json_dict().get("type", "unknown"),
                        "column": col,
                        "success": False,
                        "unexpected_count": None,
                        "unexpected_percent": None,
                        "partial_unexpected_list": [f"validation_error: {exc}"],
                    })
                    continue
            result_dict = result.to_json_dict()
            summary = summarize_single_expectation_result(result_dict)
            summaries.append(summary)

        summaries.extend(self.build_custom_type_summaries(df))

        summary_df = pd.DataFrame(summaries)
        return summary_df

    def get_passed_and_quarantine_data(self, df: pd.DataFrame):
        missing_columns = [col for col in self.required_columns if col not in df.columns]

        if missing_columns:
            quarantine_df = df.copy()
            quarantine_df["quarantine_reason"] = "missing_required_columns"
            passed_df = pd.DataFrame(columns=df.columns)
            return passed_df, quarantine_df

        if "batch_id" in df.columns and df["batch_id"].notna().any():
            batch_id = str(df["batch_id"].iloc[0])
            result_file_path = Path("validation/result_after_transformation") / f"{batch_id}_after_validation_summary.csv"
            duplicate_quarantine_file_path = Path("validation/qurantine") / f"duplicate-{batch_id}_qurantine.csv"

            if result_file_path.exists() or duplicate_quarantine_file_path.exists():
                quarantine_df = df.copy()
                quarantine_df["quarantine_reason"] = "duplicate_batch_id"
                passed_df = pd.DataFrame(columns=df.columns)
                return passed_df, quarantine_df

        failed_mask = pd.Series(False, index=df.index)
        reasons = pd.Series("", index=df.index, dtype="object")

        def add_failed_rows(condition, reason):
            nonlocal failed_mask, reasons
            failed_mask = failed_mask | condition
            reasons.loc[condition] = reasons.loc[condition].apply(
                lambda x: reason if x == "" else f"{x}, {reason}"
            )

        for column in self.required_columns:
            if column in df.columns:
                add_failed_rows(df[column].isna(), f"missing_{column}")

        add_failed_rows(df.isna().any(axis=1), "contains_null_values")

        if "batch_id" in df.columns:
            add_failed_rows(
                ~df["batch_id"].astype(str).str.match(r"^BATCH-\d{6}$", na=False),
                "invalid_batch_id_format",
            )
        if "patient_id" in df.columns:
            add_failed_rows(
                ~df["patient_id"].astype(str).str.match(r"^PAT-\d{6}$", na=False),
                "invalid_patient_id_format",
            )
        if "diagnosis_id" in df.columns:
            add_failed_rows(
                ~df["diagnosis_id"].astype(str).str.match(r"^DIAG-\d{6}$", na=False),
                "invalid_diagnosis_id_format",
            )
        if "vital_id" in df.columns:
            add_failed_rows(
                ~df["vital_id"].astype(str).str.match(r"^VITAL-\d{6}$", na=False),
                "invalid_vital_id_format",
            )

        if "diagnosis_code" in df.columns and "diagnosis_name" in df.columns:
            add_failed_rows(
                (df["diagnosis_code"] == "Need Doctor Evaluation") | (df["diagnosis_name"] == "Need Doctor Evaluation"),
                "needs_doctor_evaluation",
            )

        if "gender" in df.columns:
            add_failed_rows(df["gender"].notna() & ~df["gender"].isin(self.valid_genders), "invalid_gender")
        if "first_name" in df.columns:
            add_failed_rows(
                df["first_name"].notna() & ~df["first_name"].astype(str).str.match(self.valid_name_regex, na=False),
                "invalid_first_name_format",
            )
        if "last_name" in df.columns:
            add_failed_rows(
                df["last_name"].notna() & ~df["last_name"].astype(str).str.match(self.valid_name_regex, na=False),
                "invalid_last_name_format",
            )
        if "blood_group" in df.columns:
            add_failed_rows(df["blood_group"].notna() & ~df["blood_group"].isin(self.valid_blood_groups), "invalid_blood_group")
        if "marital_status" in df.columns:
            add_failed_rows(df["marital_status"].notna() & ~df["marital_status"].isin(self.valid_marital_status), "invalid_marital_status")
        if "city" in df.columns:
            add_failed_rows(df["city"].notna() & ~df["city"].isin(self.valid_cities), "invalid_city")
        if "country" in df.columns:
            add_failed_rows(df["country"].notna() & ~df["country"].isin(self.valid_country), "invalid_country")
        if "severity" in df.columns:
            add_failed_rows(df["severity"].notna() & ~df["severity"].isin(self.valid_severity), "invalid_severity")
        if "status" in df.columns:
            add_failed_rows(df["status"].notna() & ~df["status"].isin(self.valid_status), "invalid_status")
        if "disease_recovery_status" in df.columns:
            add_failed_rows(
                df["disease_recovery_status"].notna() & ~df["disease_recovery_status"].isin(self.valid_recovery_status),
                "invalid_disease_recovery_status",
            )

        if "diagnosis_code" in df.columns:
            add_failed_rows(
                df["diagnosis_code"].notna() & ~df["diagnosis_code"].isin(self.valid_diagnosis_map.keys()),
                "invalid_diagnosis_code",
            )
        if "diagnosis_name" in df.columns:
            add_failed_rows(
                df["diagnosis_name"].notna() & ~df["diagnosis_name"].isin(self.valid_diagnosis_map.values()),
                "invalid_diagnosis_name",
            )

        if "diagnosis_code" in df.columns and "diagnosis_name" in df.columns:
            diagnosis_mismatch = pd.Series(False, index=df.index)
            for index, row in df.iterrows():
                code = row["diagnosis_code"]
                name = row["diagnosis_name"]

                if code == "Need Doctor Evaluation" or name == "Need Doctor Evaluation":
                    continue

                if pd.notna(code) and pd.notna(name) and code in self.valid_diagnosis_map:
                    if self.valid_diagnosis_map[code] != name:
                        diagnosis_mismatch.loc[index] = True
                elif pd.notna(code) and pd.notna(name) and code not in self.valid_diagnosis_map:
                    diagnosis_mismatch.loc[index] = True

            add_failed_rows(diagnosis_mismatch, "invalid_diagnosis_mapping")

        if "date_of_birth" in df.columns:
            add_failed_rows(
                df["date_of_birth"].notna()
                & (df["date_of_birth"] != "Not declared")
                & ~df["date_of_birth"].astype(str).str.match(r"^\d{4}-\d{2}-\d{2}$", na=False),
                "invalid_date_of_birth_format",
            )
        if "diagnosis_date" in df.columns:
            add_failed_rows(
                df["diagnosis_date"].notna() & ~df["diagnosis_date"].astype(str).str.match(r"^\d{4}-\d{2}-\d{2}$", na=False),
                "invalid_diagnosis_date_format",
            )
        if "recorded_at" in df.columns:
            add_failed_rows(
                df["recorded_at"].notna() & ~df["recorded_at"].astype(str).str.match(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}$", na=False),
                "invalid_recorded_at_format",
            )

        if "age" in df.columns:
            age_values = df["age"].astype(str)
            age = pd.to_numeric(df["age"], errors="coerce")
            add_failed_rows((age_values != "Not declared") & df["age"].notna() & age.isna(), "invalid_age_numeric")
            add_failed_rows((age_values != "Not declared") & df["age"].notna() & ((age < 1) | (age > 100)), "invalid_age_range")
            add_failed_rows(df["age"].notna() & ~age_values.str.match(r"^(Not declared|-?\d+(?:\.0+)?)$", na=False), "invalid_age_integer_type")

        if "heart_rate" in df.columns:
            heart_rate = pd.to_numeric(df["heart_rate"], errors="coerce")
            add_failed_rows(df["heart_rate"].notna() & heart_rate.isna(), "invalid_heart_rate_numeric")
            add_failed_rows(df["heart_rate"].notna() & ((heart_rate < 40) | (heart_rate > 140)), "invalid_heart_rate_range")
            add_failed_rows(df["heart_rate"].notna() & ~df["heart_rate"].astype(str).str.match(r"^-?\d+(?:\.0+)?$", na=False), "invalid_heart_rate_integer_type")

        if "systolic_bp" in df.columns:
            systolic_bp = pd.to_numeric(df["systolic_bp"], errors="coerce")
            add_failed_rows(df["systolic_bp"].notna() & systolic_bp.isna(), "invalid_systolic_bp_numeric")
            add_failed_rows(df["systolic_bp"].notna() & ((systolic_bp < 80) | (systolic_bp > 220)), "invalid_systolic_bp_range")
            add_failed_rows(df["systolic_bp"].notna() & ~df["systolic_bp"].astype(str).str.match(r"^-?\d+(?:\.0+)?$", na=False), "invalid_systolic_bp_integer_type")

        if "diastolic_bp" in df.columns:
            diastolic_bp = pd.to_numeric(df["diastolic_bp"], errors="coerce")
            add_failed_rows(df["diastolic_bp"].notna() & diastolic_bp.isna(), "invalid_diastolic_bp_numeric")
            add_failed_rows(df["diastolic_bp"].notna() & ((diastolic_bp < 40) | (diastolic_bp > 130)), "invalid_diastolic_bp_range")
            add_failed_rows(df["diastolic_bp"].notna() & ~df["diastolic_bp"].astype(str).str.match(r"^-?\d+(?:\.0+)?$", na=False), "invalid_diastolic_bp_integer_type")

        if "temperature" in df.columns:
            temperature = pd.to_numeric(df["temperature"], errors="coerce")
            add_failed_rows(df["temperature"].notna() & temperature.isna(), "invalid_temperature_numeric")
            add_failed_rows(df["temperature"].notna() & ((temperature < 34) | (temperature > 42)), "invalid_temperature_range")
            add_failed_rows(df["temperature"].notna() & ~df["temperature"].astype(str).str.match(r"^-?\d+\.\d+$", na=False), "invalid_temperature_float_type")

        if "respiratory_rate" in df.columns:
            respiratory_rate = pd.to_numeric(df["respiratory_rate"], errors="coerce")
            add_failed_rows(df["respiratory_rate"].notna() & respiratory_rate.isna(), "invalid_respiratory_rate_numeric")
            add_failed_rows(df["respiratory_rate"].notna() & ((respiratory_rate < 8) | (respiratory_rate > 40)), "invalid_respiratory_rate_range")
            add_failed_rows(df["respiratory_rate"].notna() & ~df["respiratory_rate"].astype(str).str.match(r"^-?\d+(?:\.0+)?$", na=False), "invalid_respiratory_rate_integer_type")

        if "oxygen_saturation" in df.columns:
            oxygen_saturation = pd.to_numeric(df["oxygen_saturation"], errors="coerce")
            add_failed_rows(df["oxygen_saturation"].notna() & oxygen_saturation.isna(), "invalid_oxygen_saturation_numeric")
            add_failed_rows(df["oxygen_saturation"].notna() & ((oxygen_saturation < 70) | (oxygen_saturation > 100)), "invalid_oxygen_saturation_range")
            add_failed_rows(df["oxygen_saturation"].notna() & ~df["oxygen_saturation"].astype(str).str.match(r"^-?\d+(?:\.0+)?$", na=False), "invalid_oxygen_saturation_integer_type")

        if "blood_glucose" in df.columns:
            blood_glucose = pd.to_numeric(df["blood_glucose"], errors="coerce")
            add_failed_rows(df["blood_glucose"].notna() & blood_glucose.isna(), "invalid_blood_glucose_numeric")
            add_failed_rows(df["blood_glucose"].notna() & ((blood_glucose < 40) | (blood_glucose > 400)), "invalid_blood_glucose_range")
            add_failed_rows(df["blood_glucose"].notna() & ~df["blood_glucose"].astype(str).str.match(r"^-?\d+(?:\.0+)?$", na=False), "invalid_blood_glucose_integer_type")

        if "bmi" in df.columns:
            bmi = pd.to_numeric(df["bmi"], errors="coerce")
            add_failed_rows(df["bmi"].notna() & bmi.isna(), "invalid_bmi_numeric")
            add_failed_rows(df["bmi"].notna() & ((bmi < 10) | (bmi > 60)), "invalid_bmi_range")
            add_failed_rows(df["bmi"].notna() & ~df["bmi"].astype(str).str.match(r"^-?\d+\.\d+$", na=False), "invalid_bmi_float_type")

        passed_df = df[~failed_mask].copy()
        quarantine_df = df[failed_mask].copy()

        if not quarantine_df.empty:
            quarantine_df["quarantine_reason"] = reasons.loc[failed_mask].values

        return passed_df, quarantine_df

    def validate_and_save(self, df: pd.DataFrame, batch_id: str):
        results_df = self.validate(df, batch_id)
        passed_df, quarantine_df = self.get_passed_and_quarantine_data(df)

        result_path = Path("validation/result_after_transformation")
        result_path.mkdir(parents=True, exist_ok=True)

        quarantine_path = Path("validation/qurantine")
        quarantine_path.mkdir(parents=True, exist_ok=True)

        result_file_path = result_path / f"{batch_id}_after_validation_summary.csv"

        if not quarantine_df.empty and quarantine_df["quarantine_reason"].eq("duplicate_batch_id").all():
            quarantine_file_path = quarantine_path / f"duplicate-{batch_id}_qurantine.csv"
        else:
            quarantine_file_path = quarantine_path / f"{batch_id}_qurantine.csv"

        results_df.to_csv(result_file_path, index=False)
        quarantine_df.to_csv(quarantine_file_path, index=False)

        return results_df, passed_df, quarantine_df
