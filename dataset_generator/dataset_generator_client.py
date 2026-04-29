import json
import random
from pathlib import Path
from typing import Dict, Any

import requests
import google.generativeai as genai

from config import Config


class DatasetGeneratorClient:
    def __init__(self):
        self._validate_config()
        self._setup_models()
        self.base_prompt = self._load_prompt()

    # ----------------------------
    # Public method
    # ----------------------------
    def generate_healthcare_data(self) -> Dict[str, Any]:
        text = self._generate_text()
        data = self._extract_json(text)
        return self._attach_batch_metadata(data)

    # ----------------------------
    # Setup helpers
    # ----------------------------
    def _validate_config(self) -> None:
        if not Config.GEMINI_API_KEY:
            raise RuntimeError("GEMINI_API_KEY is missing in .env")
        if not Config.OLLAMA_MODEL:
            raise RuntimeError("OLLAMA_MODEL is missing in .env")
        if not Config.OLLAMA_BASE_URL:
            raise RuntimeError("OLLAMA_BASE_URL is missing in .env")

    def _setup_models(self) -> None:
        genai.configure(api_key=Config.GEMINI_API_KEY)
        self.gemini_model = genai.GenerativeModel("gemini-2.0-flash")
        self.ollama_model = Config.OLLAMA_MODEL
        self.ollama_base_url = Config.OLLAMA_BASE_URL.rstrip("/")

    def _load_prompt(self) -> str:
        return Path("dataset_generator/base_prompt.txt").read_text(encoding="utf-8")

    # ----------------------------
    # Generation logic
    # ----------------------------
    def _generate_text(self) -> str:
        try:
            return self._generate_with_gemini()
        except Exception as gemini_error:
            return self._fallback_to_ollama(gemini_error)

    def _generate_with_gemini(self) -> str:
        response = self.gemini_model.generate_content(self.base_prompt)
        return (response.text or "").strip()

    def _fallback_to_ollama(self, gemini_error: Exception) -> str:
        try:
            response = requests.post(
                f"{self.ollama_base_url}/api/generate",
                json={
                    "model": self.ollama_model,
                    "prompt": self.base_prompt,
                    "stream": False,
                    "format": "json",
                },
                timeout=600,
            )
            response.raise_for_status()

            text = (response.json().get("response") or "").strip()
            if not text:
                raise RuntimeError("Ollama returned an empty response.")

            return text

        except Exception as ollama_error:
            raise RuntimeError(
                f"Gemini failed: {gemini_error} | Ollama failed: {ollama_error}"
            ) from ollama_error

    # ----------------------------
    # Data processing
    # ----------------------------
    def _extract_json(self, text: str) -> Dict[str, Any]:
        cleaned_text = self._clean_code_block(text)

        try:
            return json.loads(cleaned_text)
        except json.JSONDecodeError as exc:
            raise RuntimeError(f"Failed to parse JSON: {exc}") from exc

    def _clean_code_block(self, text: str) -> str:
        if text.startswith("```"):
            return "\n".join(text.split("\n")[1:-1]).strip()
        return text

    def _attach_batch_metadata(self, data: Dict[str, Any]) -> Dict[str, Any]:
        batch_id = f"BATCH-{random.randint(100000, 999999)}"
        data["batch_id"] = batch_id

        for record in data.get("records", []):
            record["batch_id"] = batch_id

        return data