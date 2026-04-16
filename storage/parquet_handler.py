import os
from datetime import datetime
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq


def generate_filename(prefix="raw"):
    """
    Generate a filename with a timestamp.

    Args:
        prefix (str): The prefix for the filename.

    Returns:
        str: The generated filename.
    """
    timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
    return f"{prefix}_{timestamp}.parquet"


def write_parquet(data, base_path: str, filename=None) -> str:
    """
    Write data to a Parquet file.

    Args:
        data: The data to write, either as a dict of columns or a list of records.
        base_path (str): The directory where the Parquet file will be saved.
        filename (str, optional): The name of the Parquet file. If not provided, a name will be generated.

    Returns:
        str: The file path of the written Parquet file.
    """

    if isinstance(data, list):
        df = pd.DataFrame(data)

    elif isinstance(data, dict):
        if all(isinstance(v, list) for v in data.values()):
            df = pd.DataFrame(data) 
        else:
            df = pd.DataFrame([data]) 

    elif isinstance(data, pd.DataFrame):
        df = data

    else:
        raise ValueError("Unsupported data format")

    os.makedirs(base_path, exist_ok=True)

    if filename is None:
        filename = generate_filename()
    filepath = os.path.join(base_path, filename)

    try:
        table = pa.Table.from_pandas(df)
        pq.write_table(table, filepath)
    except Exception as e:
        print(f"Error writing Parquet file {filepath}: {e}")
        return None

    return filepath

def read_parquet(file_path: str) -> pd.DataFrame:
    """
    Read a Parquet file into a DataFrame.

    Args:
        file_path (str): The path to the Parquet file.

    Returns:
        pd.DataFrame: The data read from the Parquet file.
    """
    try:
        df = pd.read_parquet(file_path)
        return df
    except Exception as e:
        print(f"Error reading Parquet file {file_path}: {e}")
        return None
