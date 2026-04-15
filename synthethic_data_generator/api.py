from fastapi import FastAPI
from main import generate_data
from config import Config

app = FastAPI()

@app.get("/data")
def get_data():
    """
    Endpoint to fetch generated data.

    Returns:
        dict: A dictionary containing the status and the generated data or an error message.
    """
    try:
        data = generate_data()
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