import requests

def fetch_data(api_url: str):
    """
    Fetch data from the given API URL.

    Args:
        api_url (str): The URL of the API endpoint.

    Returns:
        dict: The JSON response from the API.
    """
    try:
        response = requests.get(api_url)
        response.raise_for_status()
        return response.json()
    except requests.RequestException as e:
        print(f"Error fetching data from {api_url}: {e}")
        return None