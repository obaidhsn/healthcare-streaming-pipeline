import io
import logging
from contextlib import redirect_stdout, redirect_stderr
from pathlib import Path
from typing import Any, Dict, List, Tuple

import pandas as pd
import great_expectations as gx


# ----------------------------
# Helper Functions
# ----------------------------
def build_batch_from_dataframe(df: pd.DataFrame, name: str):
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
    }


# ----------------------------
# Validation Rules Engine
# ----------------------------
class ValidationRules:
    def __init__(self):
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

    def apply_regex(self, df: pd.DataFrame, col: str) -> pd.Series:
        return ~df[col].astype(str).str.match(self.regex_rules[col], na=False)

    def apply_range(self, df: pd.DataFrame, col: str) -> pd.Series:
        values = pd.to_numeric(df[col], errors="coerce")
        low, high = self.range_rules[col]
        return values.notna() & ((values < low) | (values > high))


# ----------------------------
# Main Validator
# ----------------------------
class DataValidator:
    def __init__(self):
        logging.getLogger("great_expectations").setLevel(logging.ERROR)
        self.rules = ValidationRules()

    # ----------------------------
    # GE Validation
    # ----------------------------
    def validate(self, df: pd.DataFrame, batch_id: str) -> pd.DataFrame:
        batch = build_batch_from_dataframe(df, batch_id)

        expectations = [
            gx.expectations.ExpectTableRowCountToBeBetween(min_value=1)
        ]

        summaries = []
        for exp in expectations:
            with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
                result = batch.validate(exp)
            summaries.append(summarize_result(result.to_json_dict()))

        return pd.DataFrame(summaries)

    # ----------------------------
    # Rule-based validation
    # ----------------------------
    def split_valid_invalid(self, df: pd.DataFrame) -> Tuple[pd.DataFrame, pd.DataFrame]:
        failed_mask = pd.Series(False, index=df.index)
        reasons = pd.Series("", index=df.index, dtype="object")

        def mark(condition, reason):
            nonlocal failed_mask, reasons
            failed_mask |= condition
            reasons.loc[condition] = reasons.loc[condition].apply(
                lambda x: reason if x == "" else f"{x}, {reason}"
            )

        # Regex validation
        for col in self.rules.regex_rules:
            if col in df.columns:
                mark(self.rules.apply_regex(df, col), f"invalid_{col}_format")

        # Range validation
        for col in self.rules.range_rules:
            if col in df.columns:
                mark(self.rules.apply_range(df, col), f"invalid_{col}_range")

        passed = df[~failed_mask].copy()
        failed = df[failed_mask].copy()

        if not failed.empty:
            failed["quarantine_reason"] = reasons.loc[failed_mask]

        return passed, failed

    # ----------------------------
    # Save Results
    # ----------------------------
    def save_results(
        self,
        results_df: pd.DataFrame,
        passed_df: pd.DataFrame,
        failed_df: pd.DataFrame,
        batch_id: str,
    ):
        base = Path("validation")
        result_path = base / "results"
        quarantine_path = base / "quarantine"

        result_path.mkdir(parents=True, exist_ok=True)
        quarantine_path.mkdir(parents=True, exist_ok=True)

        results_df.to_csv(result_path / f"{batch_id}_summary.csv", index=False)
        failed_df.to_csv(quarantine_path / f"{batch_id}_failed.csv", index=False)

    # ----------------------------
    # Full pipeline
    # ----------------------------
    def run(self, df: pd.DataFrame, batch_id: str):
        results_df = self.validate(df, batch_id)
        passed_df, failed_df = self.split_valid_invalid(df)

        self.save_results(results_df, passed_df, failed_df, batch_id)

        return results_df, passed_df, failed_df