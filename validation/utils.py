"""Shared validation utilities (Great Expectations helpers)."""
import io
import logging
from contextlib import redirect_stderr, redirect_stdout
from datetime import datetime, timezone
from typing import Any, Dict, List

import great_expectations as gx
import pandas as pd
from pymongo import MongoClient

from config import Config


def configure_gx_logging() -> None:
    logging.getLogger("great_expectations").setLevel(logging.ERROR)


def get_mongo_client() -> MongoClient:
    if not Config.MONGODB_URI:
        raise RuntimeError("MONGODB_URI is missing in .env")
    return MongoClient(Config.MONGODB_URI)


def save_validation_summary_to_mongo(
    results_df: pd.DataFrame,
    batch_id: str,
    stage: str,
) -> None:
    """Save a validation summary DataFrame into MongoDB."""
    if results_df.empty:
        return

    client = get_mongo_client()
    db = client[Config.MONGODB_DB_NAME]
    collection = db[Config.MONGODB_VALIDATION_SUMMARIES_COLLECTION]

    document = {
        "batch_id": batch_id,
        "stage": stage,
        "validated_at": datetime.now(timezone.utc).isoformat(),
        "summary": results_df.to_dict(orient="records"),
    }
    collection.insert_one(document)
    client.close()


def build_batch_from_dataframe(
    df: pd.DataFrame,
    source_name: str,
    asset_name: str,
    batch_name: str,
):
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
        "severity": kwargs.get("severity", "warning"),
        "success": result_dict.get("success"),
        "unexpected_count": result.get("unexpected_count"),
        "unexpected_percent": result.get("unexpected_percent"),
        "partial_unexpected_list": result.get("partial_unexpected_list", []),
    }


def run_expectations(batch, expectations: List[Any]) -> List[Dict[str, Any]]:
    summaries: List[Dict[str, Any]] = []
    for expectation in expectations:
        with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            result = batch.validate(expectation)
        result_dict = result.to_json_dict()
        summaries.append(summarize_single_expectation_result(result_dict))
    return summaries
