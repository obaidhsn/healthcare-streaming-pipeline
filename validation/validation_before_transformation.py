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
        self.valid_name_regex = r"^(Not declared|[A-Z][a-z]*(?: [A-Z][a-z]*)*)$"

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
                    severity="warning",
                ),
                gx.expectations.ExpectColumnValuesToMatchRegex(
                    column="first_name",
                    regex=self.valid_name_regex,
                    severity="warning",
                ),
                gx.expectations.ExpectColumnValuesToMatchRegex(
                    column="last_name",
                    regex=self.valid_name_regex,
                    severity="warning",
                ),
                gx.expectations.ExpectColumnValuesToBeInSet(
                    column="blood_group",
                    value_set=["A+", "A-", "B+", "B-", "O+", "O-", "AB+", "AB-", "Not declared"],
                    severity="warning",
                ),
                gx.expectations.ExpectColumnValuesToBeInSet(
                    column="marital_status",
                    value_set=["Single", "Married", "Divorced", "Widowed", "Not declared"],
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
                    severity="warning",
                ),
                gx.expectations.ExpectColumnValuesToBeInSet(
                    column="country",
                    value_set=["Pakistan"],
                    severity="warning",
                ),
                gx.expectations.ExpectColumnValuesToBeInSet(
                    column="severity",
                    value_set=["Low", "Medium", "High", "Need Doctor Evaluation"],
                    severity="warning",
                ),
                gx.expectations.ExpectColumnValuesToBeInSet(
                    column="status",
                    value_set=["Active", "Inactive", "under treatment"],
                    severity="warning",
                ),
                gx.expectations.ExpectColumnValuesToBeInSet(
                    column="disease_recovery_status",
                    value_set=["Recovered", "Not Recovered"],
                    severity="warning",
                ),
                gx.expectations.ExpectColumnValuesToBeInSet(
                    column="diagnosis_code",
                    value_set=["E11", "I10", "J45", "E78", "K21", "M54", "N18", "I25", "J44", "M19", "E03", "D64", "Need Doctor Evaluation"],
                    severity="warning",
                ),

                gx.expectations.ExpectColumnValuesToMatchRegex(column="date_of_birth", regex=r"^(\d{4}-\d{2}-\d{2}|Not declared)$", severity="warning"),
                gx.expectations.ExpectColumnValuesToMatchRegex(column="diagnosis_date", regex=r"^\d{4}-\d{2}-\d{2}$", severity="warning"),
                gx.expectations.ExpectColumnValuesToMatchRegex(column="recorded_at", regex=r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}$", severity="warning"),

                gx.expectations.ExpectColumnValuesToBeBetween(column="age", min_value=1, max_value=100, severity="warning"),
                gx.expectations.ExpectColumnValuesToBeBetween(column="heart_rate", min_value=40, max_value=140, severity="warning"),
                gx.expectations.ExpectColumnValuesToBeBetween(column="systolic_bp", min_value=80, max_value=220, severity="warning"),
                gx.expectations.ExpectColumnValuesToBeBetween(column="diastolic_bp", min_value=40, max_value=130, severity="warning"),
                gx.expectations.ExpectColumnValuesToBeBetween(column="temperature", min_value=34, max_value=42, severity="warning"),
                gx.expectations.ExpectColumnValuesToBeBetween(column="respiratory_rate", min_value=8, max_value=40, severity="warning"),
                gx.expectations.ExpectColumnValuesToBeBetween(column="oxygen_saturation", min_value=70, max_value=100, severity="warning"),
                gx.expectations.ExpectColumnValuesToBeBetween(column="blood_glucose", min_value=40, max_value=400, severity="warning"),
                gx.expectations.ExpectColumnValuesToBeBetween(column="bmi", min_value=10, max_value=60, severity="warning"),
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

        source_name = f"before_source_{batch_id}"
        asset_name = f"before_asset_{batch_id}"
        batch_name = f"before_batch_{batch_id}"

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

    def validate_and_save(self, df: pd.DataFrame, batch_id: str) -> pd.DataFrame:
        results_df = self.validate(df, batch_id)

        output_path = Path("validation/result_before_transformation")
        output_path.mkdir(parents=True, exist_ok=True)

        file_path = output_path / f"{batch_id}_before_validation_summary.csv"
        results_df.to_csv(file_path, index=False)

        return results_df
