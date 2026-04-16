import pandas as pd
import great_expectations as gx


class DataValidator:
    def __init__(self):
        pass

    def validate(self, df: pd.DataFrame) -> pd.DataFrame:
        gx_df = gx.dataset.PandasDataset(df)

        results = []

        def extract(name, res):
            return {
                "check": name,
                "passed": res["success"],
                "unexpected_count": res["result"].get("unexpected_count", 0),
            }

        # Required checks
        results.append(
            extract(
                "patient_id_not_null",
                gx_df.expect_column_values_to_not_be_null("patient_id"),
            )
        )

        results.append(
            extract(
                "patient_id_unique",
                gx_df.expect_column_values_to_be_unique("patient_id"),
            )
        )

        # Optional checks (safe for flexible schema)
        if "gender" in df.columns:
            results.append(
                extract(
                    "valid_gender",
                    gx_df.expect_column_values_to_be_in_set(
                        "gender", ["Male", "Female", "Other"]
                    ),
                )
            )

        if "heart_rate" in df.columns:
            results.append(
                extract(
                    "heart_rate_range",
                    gx_df.expect_column_values_to_be_between(
                        "heart_rate", 40, 180
                    ),
                )
            )

        if "bmi" in df.columns:
            results.append(
                extract(
                    "bmi_range",
                    gx_df.expect_column_values_to_be_between(
                        "bmi", 10, 60
                    ),
                )
            )

        return pd.DataFrame(results)