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


def write_parquet(data, base_path: str) -> str:
    """
    Write data to a Parquet file.

    Args:
        data: The data to write, either as a dict of columns or a list of records.
        base_path (str): The directory where the Parquet file will be saved.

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

    else:
        raise ValueError("Unsupported data format")

    os.makedirs(base_path, exist_ok=True)

    filename = generate_filename()
    filepath = os.path.join(base_path, filename)

    table = pa.Table.from_pandas(df)
    pq.write_table(table, filepath)

    return filepath