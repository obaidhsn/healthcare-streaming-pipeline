import pandas as pd
import great_expectations as gx
from pathlib import Path


def validate_data(batch_id):
    # -----------------------------
    # 1. Load cleaned data
    # -----------------------------
    input_path = Path(f"data/processed/clean_{batch_id}.csv")
    df = pd.read_csv(input_path)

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
    # 3. Save validation report
    # -----------------------------
    report_df = pd.DataFrame(results, columns=["check", "passed", "unexpected_count"])

    output_path = Path("validation/results")
    output_path.mkdir(parents=True, exist_ok=True)

    file_path = output_path / f"report_{batch_id}.csv"
    report_df.to_csv(file_path, index=False)

    print(f"\nValidation report saved at: {file_path}")
    print("\nReport:\n", report_df)

    return report_df


# -----------------------------
# Entry point
# -----------------------------
if __name__ == "__main__":
    validate_data(batch_id="batch_1")
