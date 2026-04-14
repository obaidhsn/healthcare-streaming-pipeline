from ingestion.api_client import fetch_data
from storage.parquet_writer import write_parquet
from config import Config

def main():
    api_url = Config.INGESTION_API_URL
    data = fetch_data(api_url)

    if data:
        base_path = Config.RAW_DATA_PATH
        file_path = write_parquet(data, base_path)
        print(f"Data written to {file_path}")
    else:
        print("No data to write.")


if __name__ == "__main__":  
    main()