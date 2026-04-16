import os
import json
import requests
import google.generativeai as genai
from dotenv import load_dotenv

load_dotenv()
genai.configure(api_key=os.getenv("GEMINI_API_KEY"))

def generate_healthcare_data(prompt):
    gemini_api_key = os.getenv("GEMINI_API_KEY")
    ollama_model = os.getenv("OLLAMA_MODEL")
    ollama_base_url = os.getenv("OLLAMA_BASE_URL")

    if not gemini_api_key:
        raise RuntimeError("GEMINI_API_KEY is missing in .env")

    if not ollama_model:
        raise RuntimeError("OLLAMA_MODEL is missing in .env")

    if not ollama_base_url:
        raise RuntimeError("OLLAMA_BASE_URL is missing in .env")

    try:
        model = genai.GenerativeModel("gemini-2.5-flash")
        response = model.generate_content(prompt)
        text = response.text.strip()
    except Exception as gemini_error:
        try:
            response = requests.post(
                f"{ollama_base_url.rstrip('/')}/api/generate",
                json={
                    "model": ollama_model,
                    "prompt": prompt,
                    "stream": False,
                    "format": "json",
                },
                timeout=600,
            )
            response.raise_for_status()
            ollama_response = response.json()
            text = (ollama_response.get("response") or "").strip()

            if not text:
                raise RuntimeError("Ollama returned an empty response.")
        except Exception as ollama_error:
            raise RuntimeError(
                f"Gemini request failed: {gemini_error} | "
                f"Ollama request failed: {ollama_error}"
            ) from ollama_error

    if text.startswith("```"):
        text = "\n".join(text.split("\n")[1:-1]).strip()

    try:
        return json.loads(text)
    except json.JSONDecodeError as json_error:
        raise RuntimeError(f"Model returned invalid JSON: {json_error}") from json_error