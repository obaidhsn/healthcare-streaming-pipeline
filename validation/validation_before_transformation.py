import io
import logging
from contextlib import redirect_stdout, redirect_stderr
from pathlib import Path
from typing import Any, Dict, List

import pandas as pd
import great_expectations as gx


# ----------------------------
# Helpers
# ----------------------------
def build_batch(df: pd.DataFrame, name: str):
    context = gx.get_context()
    source = context.data_sources.add_pandas(name=f"{name}_source")
    asset = source.add_dataframe_asset(name=f"{name}_asset")
    batch_def = asset.add_batch_definition_whole_dataframe(f"{name}_batch")
    return batch_def.get_batch(batch_parameters={"dataframe": df})


def summarize_result(result_dict: Dict[str, Any]) -> Dict[str, Any]:
    config = result_dict.get("expectation_config", {})
    result = result_dict.get("result", {})
    kwargs = config.get("kwargs", {})

    return {
        "expectation_type": config.get("type", "unknown"),
        "column": kwargs.get("column"),
        "success": result_dict.get("success"),
        "unexpected_count": result.get("unexpected_count"),
        "unexpected_percent": result.get("unexpected_percent"),
        "partial_unexpected_list": result.get("partial_unexpected_list", []),
    }


# ----------------------------
# Expectation Builder
# ----------------------------
class ExpectationBuilder:
    def __init__(self):
        self.required_columns = [
            "batch_id", "patient_id", "first_name", "last_name",
            "gender", "date_of_birth", "age", "blood_group",
            "marital_status", "city", "country",
            "diagnosis_id", "diagnosis_code", "diagnosis_name",
            "diagnosis_date", "severity", "status",
            "disease_recovery_status", "vital_id",
            "recorded_at", "heart_rate", "systolic_bp",
            "diastolic_bp", "temperature", "respiratory_rate",
            "oxygen_saturation", "blood_glucose", "bmi",
        ]

        self.regex_rules = {
            "batch_id": r"^BATCH-\d{6}$",
            "patient_id": r"^PAT-\d{6}$",
            "diagnosis_id": r"^DIAG-\d{6}$",
            "vital_id": r"^VITAL-\d{6}$",
        }

        self.range_rules = {
            "age": (1, 100),
            "heart_rate": (40, 140),
            "systolic_bp": (80, 220),
            "diastolic_bp": (40, 130),
            "temperature": (34, 42),
            "respiratory_rate": (8, 40),
            "oxygen_saturation": (70, 100),
            "blood_glucose": (40, 400),
            "bmi": (10, 60),
        }

        self.categorical_rules = {
            "gender": ["Male", "Female", "Other", "Not declared"],
            "blood_group": ["A+", "A-", "B+", "B-", "O+", "O-", "AB+", "AB-", "Not declared"],
            "marital_status": ["Single", "Married", "Divorced", "Widowed", "Not declared"],
            "city": [
                "Karachi", "Lahore", "Islamabad", "Rawalpindi",
                "Faisalabad", "Multan", "Peshawar", "Quetta",
                "Sialkot", "Gujranwala", "Hyderabad", "Not declared"
            ],
            "country": ["Pakistan"],
            "severity": ["Low", "Medium", "High", "Need Doctor Evaluation"],
            "status": ["Active", "Inactive", "under treatment"],
            "disease_recovery_status": ["Recovered", "Not Recovered"],
        }

    def build(self) -> List[Any]:
        expectations = []

        # Required columns
        for col in self.required_columns:
            expectations.append(gx.expectations.ExpectColumnToExist(column=col))

        # Table-level
        expectations.append(gx.expectations.ExpectTableRowCountToBeBetween(min_value=1))

        # Regex rules
        for col, pattern in self.regex_rules.items():
            expectations.append(
                gx.expectations.ExpectColumnValuesToMatchRegex(column=col, regex=pattern)
            )

        # Range rules
        for col, (low, high) in self.range_rules.items():
            expectations.append(
                gx.expectations.ExpectColumnValuesToBeBetween(
                    column=col, min_value=low, max_value=high
                )
            )

        # Categorical rules
        for col, values in self.categorical_rules.items():
            expectations.append(
                gx.expectations.ExpectColumnValuesToBeInSet(
                    column=col, value_set=values
                )
            )

        return expectations


# ----------------------------
# Validator
# ----------------------------
class DataValidator:
    def __init__(self):
        logging.getLogger("great_expectations").setLevel(logging.ERROR)
        self.builder = ExpectationBuilder()

    def _prepare_dataframe(self, df: pd.DataFrame) -> pd.DataFrame:
        df = df.copy()

        numeric_cols = [
            "age", "heart_rate", "systolic_bp", "diastolic_bp",
            "temperature", "respiratory_rate",
            "oxygen_saturation", "blood_glucose", "bmi",
        ]

        for col in numeric_cols:
            if col in df.columns:
                df[col] = pd.to_numeric(df[col], errors="coerce")

        return df

    def validate(self, df: pd.DataFrame, batch_id: str) -> pd.DataFrame:
        df = self._prepare_dataframe(df)

        batch = build_batch(df, f"before_{batch_id}")
        expectations = self.builder.build()

        results = []

        for exp in expectations:
            with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
                result = batch.validate(exp)

            results.append(summarize_result(result.to_json_dict()))

        return pd.DataFrame(results)

    def validate_and_save(self, df: pd.DataFrame, batch_id: str) -> pd.DataFrame:
        results_df = self.validate(df, batch_id)

        output_dir = Path("validation/result_before_transformation")
        output_dir.mkdir(parents=True, exist_ok=True)

        results_df.to_csv(output_dir / f"{batch_id}_before_validation_summary.csv", index=False)

        return results_df