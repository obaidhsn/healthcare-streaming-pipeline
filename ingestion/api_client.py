import requests

def fetch_data(api_url: str, 
               timeout: int = 10,
               headers: dict = None,
               params: dict = None,
               data: dict = None,
               ) -> dict:
    """
    Fetch data from the given API URL.

    Args:
        api_url (str): The URL of the API endpoint.
        timeout (int): The timeout for the API request in seconds.
        headers (dict): Optional headers to include in the API request.
        params (dict): Optional query parameters to include in the API request.
        data (dict): Optional data to include in the API request.

    Returns:
        dict: The JSON response from the API.
    """
    try:
        response = requests.get(api_url, 
                                headers=headers,
                                params=params,
                                data=data,
                                timeout=timeout)
        response.raise_for_status()
        return response.json()
    except requests.Timeout as timeout_err:
        print(f"Request timed out: {timeout_err}")
        return None
    except requests.RequestException as e:
        print(f"Error fetching data from {api_url}: {e}")
        return None
    except Exception as e:
        print(f"An unexpected error occurred: {e}")
        return None