"""Ollama-based healthcare data generator."""
import requests
from pathlib import Path

from config import Config


class OllamaGenerator:
    """Generates synthetic healthcare data using a local Ollama model."""

    def __init__(self):
        self.model = Config.OLLAMA_MODEL
        self.base_url = Config.OLLAMA_BASE_URL
        self.timeout = Config.API_REQUEST_TIMEOUT
        self.base_prompt = Path("dataset_generator/base_prompt.txt").read_text(encoding="utf-8")

        if not self.model:
            raise RuntimeError("OLLAMA_MODEL is missing in .env")
        if not self.base_url:
            raise RuntimeError("OLLAMA_BASE_URL is missing in .env")

    def generate(self) -> str:
        response = requests.post(
            f"{self.base_url.rstrip('/')}/api/generate",
            json={
                "model": self.model,
                "prompt": self.base_prompt,
                "stream": False,
                "format": "json",
            },
            timeout=self.timeout,
        )
        response.raise_for_status()
        payload = response.json()
        text = (payload.get("response") or "").strip()

        if not text:
            raise RuntimeError("Ollama returned an empty response.")

        return text
