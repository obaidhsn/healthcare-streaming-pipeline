from fastapi import FastAPI
from .dataset_generator_client import DatasetGeneratorClient
from config import Config

app = FastAPI()

dataset_generator_client = DatasetGeneratorClient()

@app.get("/")
def read_root():
    return {"message": "Welcome to the Healthcare Data Generator API"}

@app.get("/data")
def get_data():
    """
    Endpoint to fetch generated data.

    Returns:
        dict: A dictionary containing the status and the generated data or an error message.
    """
    try:
        data = dataset_generator_client.generate_healthcare_data()
        return {
            "status": "success",
            "data": data
        }
    except Exception as e:
        return {
            "status": "error",
            "message": str(e)
        }
    
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host=Config.DATA_API_HOST, port=Config.DATA_API_PORT)