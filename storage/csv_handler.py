import os
from datetime import datetime
import pandas as pd


def generate_filename(prefix="raw"):
    """
    Generate a filename with a timestamp.

    Args:
        prefix (str): The prefix for the filename.

    Returns:
        str: The generated filename.
    """
    timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
    return f"{prefix}_{timestamp}.csv"


def write_csv(data, base_path: str, filename=None) -> str:
    """
    Write data to a CSV file.

    Args:
        data: The data to write, either as a dict of columns or a list of records.
        base_path (str): The directory where the CSV file will be saved.
        filename (str, optional): The name of the CSV file. If not provided, a name will be generated.

    Returns:
        str: The file path of the written CSV file.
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
        df.to_csv(filepath, index=False)
    except Exception as e:
        print(f"Error writing CSV file {filepath}: {e}")
        return None

    return filepath

def read_csv(file_path: str) -> pd.DataFrame:
    """
    Read a CSV file into a DataFrame.

    Args:
        file_path (str): The path to the CSV file.

    Returns:
        pd.DataFrame: The data read from the CSV file.
    """
    try:
        df = pd.read_csv(file_path)
        return df
    except Exception as e:
        print(f"Error reading CSV file {file_path}: {e}")
        return None
