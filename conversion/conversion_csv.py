import pandas as pd
from pathlib import Path


def process_healthcare_data(data, batch_id):
    # -----------------------------
    # 1. Directly create DataFrame (flat JSON)
    # -----------------------------
    df = pd.DataFrame(data["records"])

    # -----------------------------
    # 2. Save ONLY final merged CSV
    # -----------------------------
    output_path = Path("data/raw")
    output_path.mkdir(parents=True, exist_ok=True)

    file_path = output_path / f"raw_{batch_id}.csv"
    df.to_csv(file_path, index=False)

    print(f"File saved at: {file_path}")

    return df


