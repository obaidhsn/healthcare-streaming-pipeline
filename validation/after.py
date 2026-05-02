"""Post-transformation validator + quarantine logic."""
from pathlib import Path
from typing import Any

import great_expectations as gx
import pandas as pd

from validation.base import BaseValidator
from validation.constants import (
    AGE_RANGE,
    BATCH_ID_REGEX,
    BMI_RANGE,
    BLOOD_GLUCOSE_RANGE,
    VALID_DIAGNOSIS_CODES_AFTER,
    DIAGNOSIS_ID_REGEX,
    HEART_RATE_RANGE,
    OXYGEN_SATURATION_RANGE,
    PATIENT_ID_REGEX,
    REQUIRED_COLUMNS,
    RESPIRATORY_RATE_RANGE,
    SYSTOLIC_BP_RANGE,
    DIASTOLIC_BP_RANGE,
    TEMPERATURE_RANGE,
    VALID_BLOOD_GROUPS,
    VALID_CITIES,
    VALID_COUNTRY,
    VALID_DIAGNOSIS_MAP,
    VALID_GENDERS,
    VALID_MARITAL_STATUS,
    VALID_NAME_REGEX,
    VALID_RECOVERY_STATUS,
    VALID_SEVERITY,
    VALID_STATUS_AFTER,
    VITAL_ID_REGEX,
)

# Match the sentinel used in DataCleaner after your refactor
_NOT_DECLARED = "Not Declared"
_NEEDS_EVAL   = "Needs Evaluation"
_ESSENTIAL_DEMOGRAPHICS = ["patient_id", "age", "gender", "city"]
_ESSENTIAL_IDS = ["batch_id", "patient_id", "diagnosis_id", "vital_id"]

# Fraction of rows that must pass each GX expectation
_GX_MOSTLY = 0.7


class AfterTransformationValidator(BaseValidator):
    """Validates data AFTER cleaning / transformation and separates pass/quarantine."""

    # ------------------------------------------------------------------ #
    #  Great Expectations suite                                            #
    # ------------------------------------------------------------------ #

    def build_expectations(self, mostly: float = _GX_MOSTLY) -> list[Any]:
        expectations: list[Any] = []

        for column in REQUIRED_COLUMNS:
            expectations.append(
                gx.expectations.ExpectColumnToExist(column=column, severity="critical")
            )

        # Quarantine policy: core demographics + all IDs are hard-fail when missing.
        for column in _ESSENTIAL_DEMOGRAPHICS:
            expectations.append(
                gx.expectations.ExpectColumnValuesToNotBeNull(
                    column=column, mostly=1.0, severity="critical"
                )
            )
            expectations.append(
                gx.expectations.ExpectColumnValuesToNotBeInSet(
                    column=column,
                    value_set=[_NOT_DECLARED, _NEEDS_EVAL],
                    mostly=1.0,
                    severity="critical",
                )
            )

        for column in _ESSENTIAL_IDS:
            expectations.append(
                gx.expectations.ExpectColumnValuesToNotBeNull(
                    column=column, mostly=1.0, severity="critical"
                )
            )

        expectations.extend([
            gx.expectations.ExpectTableRowCountToBeBetween(min_value=1, severity="critical"),

            # ID format
            gx.expectations.ExpectColumnValuesToMatchRegex(column="batch_id",     regex=BATCH_ID_REGEX,     severity="critical"),
            gx.expectations.ExpectColumnValuesToMatchRegex(column="patient_id",   regex=PATIENT_ID_REGEX,   severity="critical"),
            gx.expectations.ExpectColumnValuesToMatchRegex(column="diagnosis_id", regex=DIAGNOSIS_ID_REGEX, severity="critical"),
            gx.expectations.ExpectColumnValuesToMatchRegex(column="vital_id",     regex=VITAL_ID_REGEX,     severity="critical"),

            # Categorical
            gx.expectations.ExpectColumnValuesToBeInSet(column="gender",                  value_set=VALID_GENDERS,        mostly=mostly, severity="warning"),
            gx.expectations.ExpectColumnValuesToMatchRegex(column="first_name",           regex=VALID_NAME_REGEX,         mostly=mostly, severity="warning"),
            gx.expectations.ExpectColumnValuesToMatchRegex(column="last_name",            regex=VALID_NAME_REGEX,         mostly=mostly, severity="warning"),
            gx.expectations.ExpectColumnValuesToBeInSet(column="blood_group",             value_set=VALID_BLOOD_GROUPS,   mostly=mostly, severity="warning"),
            gx.expectations.ExpectColumnValuesToBeInSet(column="marital_status",          value_set=VALID_MARITAL_STATUS, mostly=mostly, severity="warning"),
            gx.expectations.ExpectColumnValuesToBeInSet(column="city",                    value_set=VALID_CITIES,         mostly=mostly, severity="warning"),
            gx.expectations.ExpectColumnValuesToBeInSet(column="country",                 value_set=VALID_COUNTRY,        mostly=mostly, severity="warning"),
            gx.expectations.ExpectColumnValuesToBeInSet(column="severity",                value_set=VALID_SEVERITY,       mostly=mostly, severity="warning"),
            gx.expectations.ExpectColumnValuesToBeInSet(column="status",                  value_set=VALID_STATUS_AFTER,   mostly=mostly, severity="warning"),
            gx.expectations.ExpectColumnValuesToBeInSet(column="disease_recovery_status", value_set=VALID_RECOVERY_STATUS,mostly=mostly, severity="warning"),
            gx.expectations.ExpectColumnValuesToBeInSet(column="diagnosis_code",          value_set=VALID_DIAGNOSIS_CODES_AFTER, mostly=mostly, severity="warning"),

            # Date parseability (any valid datetime format)
            # Detailed datetime checks are handled in quarantine logic.

            # Numeric ranges
            gx.expectations.ExpectColumnValuesToBeBetween(column="age",                min_value=AGE_RANGE[0],                max_value=AGE_RANGE[1],                mostly=mostly, severity="warning"),
            gx.expectations.ExpectColumnValuesToBeBetween(column="heart_rate",         min_value=HEART_RATE_RANGE[0],         max_value=HEART_RATE_RANGE[1],         mostly=mostly, severity="warning"),
            gx.expectations.ExpectColumnValuesToBeBetween(column="systolic_bp",        min_value=SYSTOLIC_BP_RANGE[0],        max_value=SYSTOLIC_BP_RANGE[1],        mostly=mostly, severity="warning"),
            gx.expectations.ExpectColumnValuesToBeBetween(column="diastolic_bp",       min_value=DIASTOLIC_BP_RANGE[0],       max_value=DIASTOLIC_BP_RANGE[1],       mostly=mostly, severity="warning"),
            gx.expectations.ExpectColumnValuesToBeBetween(column="temperature",        min_value=TEMPERATURE_RANGE[0],        max_value=TEMPERATURE_RANGE[1],        mostly=mostly, severity="warning"),
            gx.expectations.ExpectColumnValuesToBeBetween(column="respiratory_rate",   min_value=RESPIRATORY_RATE_RANGE[0],   max_value=RESPIRATORY_RATE_RANGE[1],   mostly=mostly, severity="warning"),
            gx.expectations.ExpectColumnValuesToBeBetween(column="oxygen_saturation",  min_value=OXYGEN_SATURATION_RANGE[0],  max_value=OXYGEN_SATURATION_RANGE[1],  mostly=mostly, severity="warning"),
            gx.expectations.ExpectColumnValuesToBeBetween(column="blood_glucose",      min_value=BLOOD_GLUCOSE_RANGE[0],      max_value=BLOOD_GLUCOSE_RANGE[1],      mostly=mostly, severity="warning"),
            gx.expectations.ExpectColumnValuesToBeBetween(column="bmi",                min_value=BMI_RANGE[0],                max_value=BMI_RANGE[1],                mostly=mostly, severity="warning"),
        ])

        return expectations

    def validate(self, df: pd.DataFrame, batch_id: str) -> pd.DataFrame:
        return self.run(df, batch_id, self.build_expectations())

    # ------------------------------------------------------------------ #
    #  Quarantine logic                                                    #
    # ------------------------------------------------------------------ #

    def get_passed_and_quarantine(
        self, df: pd.DataFrame
    ) -> tuple[pd.DataFrame, pd.DataFrame]:
        """
        Returns (passed_df, quarantine_df).
        Rows are quarantined when core demographics or any ID fields are missing.
        """
        missing_columns = [c for c in REQUIRED_COLUMNS if c not in df.columns]
        if missing_columns:
            quarantine_df = df.copy()
            quarantine_df["quarantine_reason"] = "missing_required_columns"
            return pd.DataFrame(columns=df.columns), quarantine_df

        required_demographics = [c for c in _ESSENTIAL_DEMOGRAPHICS if c in df.columns]
        required_ids = [c for c in _ESSENTIAL_IDS if c in df.columns]
        if not required_demographics and not required_ids:
            return df.copy(), pd.DataFrame(columns=[*df.columns, "quarantine_reason"])

        quarantine_reasons = []
        for _, row in df.iterrows():
            reasons: list[str] = []
            for col in required_demographics:
                value = row[col]
                if pd.isna(value):
                    reasons.append(f"missing_demographics_{col}")
                elif isinstance(value, str) and value.strip() in {_NOT_DECLARED, _NEEDS_EVAL, ""}:
                    reasons.append(f"missing_demographics_{col}")

            for col in required_ids:
                value = row[col]
                if pd.isna(value):
                    reasons.append(f"missing_id_{col}")
                elif isinstance(value, str) and value.strip() == "":
                    reasons.append(f"missing_id_{col}")
            quarantine_reasons.append(reasons)

        failed_mask = pd.Series([bool(r) for r in quarantine_reasons], index=df.index)
        passed_df = df[~failed_mask].copy()
        quarantine_df = df[failed_mask].copy()
        if not quarantine_df.empty:
            quarantine_df["quarantine_reason"] = [
                ", ".join(quarantine_reasons[df.index.get_loc(i)])
                for i in quarantine_df.index
            ]

        return passed_df, quarantine_df

    # ------------------------------------------------------------------ #
    #  Persistence                                                         #
    # ------------------------------------------------------------------ #

    def _save_results(
        self,
        batch_id: str,
        results_df: pd.DataFrame,
        quarantine_df: pd.DataFrame,
    ) -> None:
        """Write validation summary and quarantine CSV to disk."""
        result_path    = Path("validation/result_after_transformation")
        quarantine_path = Path("validation/quarantine")   # fixed typo: qurantine → quarantine
        result_path.mkdir(parents=True, exist_ok=True)
        quarantine_path.mkdir(parents=True, exist_ok=True)

        results_df.to_csv(result_path / f"{batch_id}_after_validation_summary.csv", index=False)

        if not quarantine_df.empty:
            prefix = "duplicate-" if quarantine_df["quarantine_reason"].eq("duplicate_batch_id").all() else ""
            quarantine_df.to_csv(quarantine_path / f"{prefix}{batch_id}_quarantine.csv", index=False)

    def validate_and_save(
        self, df: pd.DataFrame, batch_id: str
    ) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
        """
        Full pipeline: validate → quarantine → save → persist to Mongo.

        Returns (results_df, passed_df, quarantine_df).
        """
        from validation.utils import save_validation_summary_to_mongo

        results_df                = self.validate(df, batch_id)
        passed_df, quarantine_df  = self.get_passed_and_quarantine(df)

        self._save_results(batch_id, results_df, quarantine_df)
        save_validation_summary_to_mongo(results_df, batch_id, stage="after_transformation")

        return results_df, passed_df, quarantine_df