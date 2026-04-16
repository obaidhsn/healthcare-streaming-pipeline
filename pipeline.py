import requests
import pandas as pd
from transformations.transformations import DataCleaner
from validation.validation import DataValidator
from storage.csv_handler import write_csv
from storage.parquet_handler import write_parquet
from storage.postgresql_handler import PostgreSQLHandler
from config import Config


def run_pipeline(batch_id):
    try:
        # Step 1: Extract
        response = requests.get(Config.DATA_API_URL, timeout=600)
        response.raise_for_status()
        data = response.json().get("data", [])

        batch_id = data['batch_id']

        df = pd.DataFrame(data['records'])
        print(f"Batch {batch_id}: Data extracted successfully.")


        # Step 2: Save raw data
        write_csv(data, Config.RAW_DATA_PATH, filename=f"{batch_id}_raw.csv")
        write_parquet(data, Config.RAW_DATA_PATH, filename=f"{batch_id}_raw.parquet")
        print(f"Batch {batch_id}: Raw data saved successfully.")

        # Step 3: Transform
        cleaner = DataCleaner()
        df = cleaner.process(df)
        print(f"Batch {batch_id}: Data transformed successfully.")

        # Step 4: Validate
        validator = DataValidator()
        validation_results = validator.validate(df)
        print(f"Batch {batch_id}: Data validation completed.")
        print(validation_results)

        # Step 5: Save Processed Data
        write_csv(df, Config.PROCESSED_DATA_PATH, filename=f"{batch_id}_processed.csv")
        write_parquet(df, Config.PROCESSED_DATA_PATH, filename=f"{batch_id}_processed.parquet")
        print(f"Batch {batch_id}: Processed data saved successfully.")

        # Step 6: Load to PostgreSQL
        pg_handler = PostgreSQLHandler(Config.POSTGRES_CONNECTION_STRING)
        pg_handler.insert_dataframe(df, table_name=f"healthcare_data")

    except Exception as e:
        print(f"Batch {batch_id}: Error in pipeline - {e}")


if __name__ == "__main__":
    NUM_BATCHES = 2  

    for i in range(1, NUM_BATCHES + 1):
        batch_id = f"batch_{i}"
        run_pipeline(batch_id)
