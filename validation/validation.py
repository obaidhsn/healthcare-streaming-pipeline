import pandas as pd
import great_expectations as gx
from streaming.consumer import consume_batch
from streaming.producer import publish_validated_batch


def validate_data():
    """
    Validate healthcare data from Kafka (healthcare_clean).

    Consumes the next available batch from healthcare_clean, runs Great Expectations
    validations, and publishes to healthcare_validated only if all checks pass.

    Returns
    -------
    pd.DataFrame
        The validation report.
    """
    # -----------------------------
    # 1. Consume cleaned data from Kafka
    # -----------------------------
    batch = consume_batch(topic="healthcare_clean", timeout_ms=30000)

    if batch is None:
        print("No data received from Kafka")
        return None

    df = pd.DataFrame(batch["records"])

    gx_df = gx.dataset.PandasDataset(df)

    # -----------------------------
    # 2. Define validations
    # -----------------------------
    results = []

    r1 = gx_df.expect_column_values_to_not_be_null("patient_id")
    results.append(("patient_id_not_null", r1["success"], r1["result"].get("unexpected_count", 0)))

    r2 = gx_df.expect_column_values_to_be_unique("patient_id")
    results.append(("patient_id_unique", r2["success"], r2["result"].get("unexpected_count", 0)))

    r3 = gx_df.expect_column_values_to_be_in_set(
        "gender", ["Male", "Female", "Other"]
    )
    results.append(("valid_gender", r3["success"], r3["result"].get("unexpected_count", 0)))

    r4 = gx_df.expect_column_values_to_be_between("heart_rate", 40, 180)
    results.append(("heart_rate_range", r4["success"], r4["result"].get("unexpected_count", 0)))

    r5 = gx_df.expect_column_values_to_be_between("bmi", 10, 60)
    results.append(("bmi_range", r5["success"], r5["result"].get("unexpected_count", 0)))

    # -----------------------------
    # 3. Create validation report
    # -----------------------------
    report_df = pd.DataFrame(results, columns=["check", "passed", "unexpected_count"])

    print(f"\nValidation report for batch {batch.get('batch_id', 'unknown')}")
    print("\nReport:\n", report_df)

    # -----------------------------
    # 4. Publish validated data to Kafka (if all checks passed)
    # -----------------------------
    if report_df["passed"].all():
        validated_batch = {
            "batch_id": batch.get("batch_id", "unknown"),
            "records": batch["records"],
            "validation": report_df.to_dict(orient="records")
        }
        publish_validated_batch(validated_batch)
        print(f"Validated data published to Kafka for batch {batch.get('batch_id', 'unknown')}")
    else:
        print(f"Validation failed for batch {batch.get('batch_id', 'unknown')}. Not publishing.")

    return report_df


# -----------------------------
# Entry point
# -----------------------------
if __name__ == "__main__":
    validate_data()
