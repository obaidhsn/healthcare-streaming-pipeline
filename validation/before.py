"""Pre-transformation validator (strict expectations)."""
from pathlib import Path
from typing import Any, List

import great_expectations as gx
import pandas as pd

from validation.base import BaseValidator
from validation.constants import (
    AGE_RANGE,
    BATCH_ID_REGEX,
    BMI_RANGE,
    BLOOD_GLUCOSE_RANGE,
    DATE_REGEX,
    DATETIME_REGEX,
    VALID_DIAGNOSIS_CODES,
    DIAGNOSIS_ID_REGEX,
    DOB_REGEX,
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
    VALID_GENDERS,
    VALID_MARITAL_STATUS,
    VALID_NAME_REGEX,
    VALID_RECOVERY_STATUS,
    VALID_SEVERITY,
    VALID_STATUS,
    VITAL_ID_REGEX,
)


class BeforeTransformationValidator(BaseValidator):
    """Validates raw data BEFORE cleaning / transformation."""

    def build_expectations(self) -> List[Any]:
        expectations = []

        for column in REQUIRED_COLUMNS:
            expectations.append(gx.expectations.ExpectColumnToExist(column=column, severity="critical"))
            expectations.append(
                gx.expectations.ExpectColumnValuesToNotBeNull(column=column, mostly=1.0, severity="critical")
            )

        expectations.extend([
            gx.expectations.ExpectTableRowCountToBeBetween(min_value=1, severity="critical"),

            gx.expectations.ExpectColumnValuesToMatchRegex(column="batch_id", regex=BATCH_ID_REGEX, severity="critical"),
            gx.expectations.ExpectColumnValuesToMatchRegex(column="patient_id", regex=PATIENT_ID_REGEX, severity="critical"),
            gx.expectations.ExpectColumnValuesToMatchRegex(column="diagnosis_id", regex=DIAGNOSIS_ID_REGEX, severity="critical"),
            gx.expectations.ExpectColumnValuesToMatchRegex(column="vital_id", regex=VITAL_ID_REGEX, severity="critical"),

            gx.expectations.ExpectColumnValuesToBeInSet(column="gender", value_set=VALID_GENDERS, severity="warning"),
            gx.expectations.ExpectColumnValuesToMatchRegex(column="first_name", regex=VALID_NAME_REGEX, severity="warning"),
            gx.expectations.ExpectColumnValuesToMatchRegex(column="last_name", regex=VALID_NAME_REGEX, severity="warning"),
            gx.expectations.ExpectColumnValuesToBeInSet(column="blood_group", value_set=VALID_BLOOD_GROUPS, severity="warning"),
            gx.expectations.ExpectColumnValuesToBeInSet(column="marital_status", value_set=VALID_MARITAL_STATUS, severity="warning"),
            gx.expectations.ExpectColumnValuesToBeInSet(column="city", value_set=VALID_CITIES, severity="warning"),
            gx.expectations.ExpectColumnValuesToBeInSet(column="country", value_set=VALID_COUNTRY, severity="warning"),
            gx.expectations.ExpectColumnValuesToBeInSet(column="severity", value_set=VALID_SEVERITY, severity="warning"),
            gx.expectations.ExpectColumnValuesToBeInSet(column="status", value_set=VALID_STATUS, severity="warning"),
            gx.expectations.ExpectColumnValuesToBeInSet(column="disease_recovery_status", value_set=VALID_RECOVERY_STATUS, severity="warning"),
            gx.expectations.ExpectColumnValuesToBeInSet(column="diagnosis_code", value_set=VALID_DIAGNOSIS_CODES, severity="warning"),

            gx.expectations.ExpectColumnValuesToMatchRegex(column="date_of_birth", regex=DOB_REGEX, severity="warning"),
            gx.expectations.ExpectColumnValuesToMatchRegex(column="diagnosis_date", regex=DATE_REGEX, severity="warning"),
            gx.expectations.ExpectColumnValuesToMatchRegex(column="recorded_at", regex=DATETIME_REGEX, severity="warning"),

            gx.expectations.ExpectColumnValuesToBeBetween(column="age", min_value=AGE_RANGE[0], max_value=AGE_RANGE[1], severity="warning"),
            gx.expectations.ExpectColumnValuesToBeBetween(column="heart_rate", min_value=HEART_RATE_RANGE[0], max_value=HEART_RATE_RANGE[1], severity="warning"),
            gx.expectations.ExpectColumnValuesToBeBetween(column="systolic_bp", min_value=SYSTOLIC_BP_RANGE[0], max_value=SYSTOLIC_BP_RANGE[1], severity="warning"),
            gx.expectations.ExpectColumnValuesToBeBetween(column="diastolic_bp", min_value=DIASTOLIC_BP_RANGE[0], max_value=DIASTOLIC_BP_RANGE[1], severity="warning"),
            gx.expectations.ExpectColumnValuesToBeBetween(column="temperature", min_value=TEMPERATURE_RANGE[0], max_value=TEMPERATURE_RANGE[1], severity="warning"),
            gx.expectations.ExpectColumnValuesToBeBetween(column="respiratory_rate", min_value=RESPIRATORY_RATE_RANGE[0], max_value=RESPIRATORY_RATE_RANGE[1], severity="warning"),
            gx.expectations.ExpectColumnValuesToBeBetween(column="oxygen_saturation", min_value=OXYGEN_SATURATION_RANGE[0], max_value=OXYGEN_SATURATION_RANGE[1], severity="warning"),
            gx.expectations.ExpectColumnValuesToBeBetween(column="blood_glucose", min_value=BLOOD_GLUCOSE_RANGE[0], max_value=BLOOD_GLUCOSE_RANGE[1], severity="warning"),
            gx.expectations.ExpectColumnValuesToBeBetween(column="bmi", min_value=BMI_RANGE[0], max_value=BMI_RANGE[1], severity="warning"),
        ])

        return expectations

    def validate(self, df: pd.DataFrame, batch_id: str) -> pd.DataFrame:
        expectations = self.build_expectations()
        return self.run(df, batch_id, expectations)

    def validate_and_save(self, df: pd.DataFrame, batch_id: str) -> pd.DataFrame:
        from validation.utils import save_validation_summary_to_mongo

        results_df = self.validate(df, batch_id)

        output_path = Path("validation/result_before_transformation")
        output_path.mkdir(parents=True, exist_ok=True)
        file_path = output_path / f"{batch_id}_before_validation_summary.csv"
        results_df.to_csv(file_path, index=False)

        save_validation_summary_to_mongo(results_df, batch_id, stage="before_transformation")
        return results_df
