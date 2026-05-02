import json
import random
import requests
import google.generativeai as genai
from pathlib import Path
from config import Config
from .python_synthetic_dataset import generate_batch

class DatasetGeneratorClient:
    def __init__(self):
        if not Config.GEMINI_API_KEY:
            raise RuntimeError("GEMINI_API_KEY is missing in .env")
        if not Config.OLLAMA_MODEL:
            raise RuntimeError("OLLAMA_MODEL is missing in .env")
        if not Config.OLLAMA_BASE_URL:
            raise RuntimeError("OLLAMA_BASE_URL is missing in .env")

        genai.configure(api_key=Config.GEMINI_API_KEY)
        self.gemini_model = genai.GenerativeModel("gemini-2.0-flash")
        self.ollama_model = Config.OLLAMA_MODEL
        self.ollama_base_url = Config.OLLAMA_BASE_URL
        self.base_prompt = Path("dataset_generator/base_prompt.txt").read_text(encoding="utf-8")

    def generate_healthcare_data(self):
        # try:
        #     response = self.gemini_model.generate_content(self.base_prompt)
        #     text = response.text.strip()
        #     print("- Gemini response received successfully.")
        # except Exception as gemini_error:
        #     print(f"Gemini request failed: {gemini_error}")
        #     try:
        #         response = requests.post(
        #             f"{self.ollama_base_url.rstrip('/')}/api/generate",
        #             json={
        #                 "model": self.ollama_model,
        #                 "prompt": self.base_prompt,
        #                 "stream": False,
        #                 "format": "json",
        #             },
        #             timeout=600,
        #         )
        #         response.raise_for_status()
        #         ollama_response = response.json()
        #         text = (ollama_response.get("response") or "").strip()

        #         if not text:
        #             raise RuntimeError("Ollama returned an empty response.")
        #     except Exception as ollama_error:
        #         print(f"Ollama request failed: {ollama_error}")
        #         raise RuntimeError(
        #             f"Gemini request failed: {gemini_error} | "
        #             f"Ollama request failed: {ollama_error}"
        #         ) from ollama_error

        # data = self.extract_json_from_response(text)
        data = generate_batch()

        batch_id = f"BATCH-{random.randint(100000, 999999)}"
        data["batch_id"] = batch_id

        for record in data.get("records", []):
            record["batch_id"] = batch_id

        return data
        
    def extract_json_from_response(self, response_text):
        if response_text.startswith("```"):
            response_text = "\n".join(response_text.split("\n")[1:-1]).strip()
        try:
            return json.loads(response_text)
        except json.JSONDecodeError as json_error:
            raise RuntimeError(f"Failed to parse JSON: {json_error}") from json_error


if __name__ == "__main__":
    client = DatasetGeneratorClient()
    generated_data = client.generate_healthcare_data()
    print(json.dumps(generated_data, indent=2))