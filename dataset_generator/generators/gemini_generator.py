"""Gemini-based healthcare data generator."""
import concurrent.futures
from pathlib import Path

import google.generativeai as genai

from config import Config


class GeminiGenerator:
    """Generates synthetic healthcare data using Google's Gemini API."""

    def __init__(self):
        self.api_key = Config.GEMINI_API_KEY
        self.timeout = Config.API_REQUEST_TIMEOUT
        self.base_prompt = Path("dataset_generator/base_prompt.txt").read_text(encoding="utf-8")

        if not self.api_key:
            raise RuntimeError("GEMINI_API_KEY is missing in .env")

        genai.configure(api_key=self.api_key)
        self.model = genai.GenerativeModel("gemini-2.0-flash")

    def generate(self) -> str:
        def _call():
            response = self.model.generate_content(self.base_prompt)
            return response.text.strip()

        with concurrent.futures.ThreadPoolExecutor(max_workers=1) as executor:
            future = executor.submit(_call)
            return future.result(timeout=self.timeout)
