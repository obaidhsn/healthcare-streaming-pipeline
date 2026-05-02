"""Base validator with shared type-checking logic."""
from typing import Any, Dict, List

import pandas as pd

from validation.constants import (
    DATE_COLUMNS,
    FLOAT_LIKE_COLUMNS,
    INTEGER_LIKE_COLUMNS,
    NUMERIC_COLUMNS,
    STRING_COLUMNS,
)
from validation.utils import build_batch_from_dataframe, configure_gx_logging, run_expectations


class BaseValidator:
    """Shared validation logic used by both before- and after-transformation validators."""

    def __init__(self):
        configure_gx_logging()

    # ------------------------------------------------------------------
    # Type checks
    # ------------------------------------------------------------------
    def _build_type_summary(
        self,
        df: pd.DataFrame,
        column: str,
        expectation_type: str,
        invalid_condition: pd.Series,
    ) -> Dict[str, Any]:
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

    def _check_string_types(self, df: pd.DataFrame) -> List[Dict[str, Any]]:
        summaries = []
        for column in STRING_COLUMNS:
            if column not in df.columns:
                continue
            invalid = df[column].notna() & ~df[column].apply(lambda v: isinstance(v, str))
            summaries.append(self._build_type_summary(df, column, "expect_column_values_to_be_string", invalid))
        return summaries

    def _check_integer_types(self, df: pd.DataFrame) -> List[Dict[str, Any]]:
        summaries = []
        for column in INTEGER_LIKE_COLUMNS:
            if column not in df.columns:
                continue
            values = df[column].astype(str)
            numeric = pd.to_numeric(df[column], errors="coerce")
            invalid = df[column].notna() & (numeric.isna() | ~values.str.match(r"^-?\d+(?:\.0+)?$", na=False))
            summaries.append(self._build_type_summary(df, column, "expect_column_values_to_be_integer_like", invalid))
        return summaries

    def _check_float_types(self, df: pd.DataFrame) -> List[Dict[str, Any]]:
        summaries = []
        for column in FLOAT_LIKE_COLUMNS:
            if column not in df.columns:
                continue
            values = df[column].astype(str)
            numeric = pd.to_numeric(df[column], errors="coerce")
            invalid = df[column].notna() & (numeric.isna() | ~values.str.match(r"^-?\d+\.\d+$", na=False))
            summaries.append(self._build_type_summary(df, column, "expect_column_values_to_be_float_like", invalid))
        return summaries

    def _check_date_types(self, df: pd.DataFrame) -> List[Dict[str, Any]]:
        summaries = []
        for column in DATE_COLUMNS:
            if column not in df.columns:
                continue
            parsed = pd.to_datetime(df[column], errors="coerce")
            invalid = df[column].notna() & parsed.isna()
            summaries.append(self._build_type_summary(df, column, "expect_column_values_to_be_date", invalid))
        return summaries

    def build_custom_type_summaries(self, df: pd.DataFrame) -> List[Dict[str, Any]]:
        summaries = []
        summaries.extend(self._check_string_types(df))
        summaries.extend(self._check_integer_types(df))
        summaries.extend(self._check_float_types(df))
        summaries.extend(self._check_date_types(df))
        return summaries

    # ------------------------------------------------------------------
    # Numeric coercion helper
    # ------------------------------------------------------------------
    @staticmethod
    def coerce_numeric(df: pd.DataFrame) -> pd.DataFrame:
        df = df.copy()
        for column in NUMERIC_COLUMNS:
            if column in df.columns:
                df[column] = pd.to_numeric(df[column], errors="coerce")
        return df

    # ------------------------------------------------------------------
    # Core run
    # ------------------------------------------------------------------
    def run(self, df: pd.DataFrame, batch_id: str, expectations: List[Any]) -> pd.DataFrame:
        validation_df = self.coerce_numeric(df)

        batch = build_batch_from_dataframe(
            validation_df,
            source_name=f"source_{batch_id}",
            asset_name=f"asset_{batch_id}",
            batch_name=f"batch_{batch_id}",
        )

        summaries = run_expectations(batch, expectations)
        summaries.extend(self.build_custom_type_summaries(df))

        return pd.DataFrame(summaries)
