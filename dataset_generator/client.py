"""Dataset generator client with Gemini -> Ollama -> Python fallback."""
import json
import random

from dataset_generator.generators.gemini_generator import GeminiGenerator
from dataset_generator.generators.ollama_generator import OllamaGenerator
from dataset_generator.generators.python_generator import PythonGenerator


class DatasetGeneratorClient:
    """Orchestrates data generation across multiple providers with fallback."""

    def __init__(self):
        self.gemini = None
        self.ollama = None
        self.python = PythonGenerator()

        try:
            self.gemini = GeminiGenerator()
        except RuntimeError:
            pass

        try:
            self.ollama = OllamaGenerator()
        except RuntimeError:
            pass

    @staticmethod
    def _extract_json(text: str) -> dict:
        if text.startswith("```"):
            text = "\n".join(text.split("\n")[1:-1]).strip()
        try:
            return json.loads(text)
        except json.JSONDecodeError as exc:
            raise RuntimeError(f"Failed to parse JSON: {exc}") from exc

    def generate_healthcare_data(self) -> dict:
        errors = []

        if self.gemini:
            try:
                text = self.gemini.generate()
                print("- Gemini response received successfully.")
                data = self._extract_json(text)
            except Exception as exc:
                print(f"Gemini request failed: {exc}")
                errors.append(f"Gemini: {exc}")
            else:
                return self._attach_batch_id(data)

        if self.ollama:
            try:
                text = self.ollama.generate()
                print("- Ollama response received successfully.")
                data = self._extract_json(text)
            except Exception as exc:
                print(f"Ollama request failed: {exc}")
                errors.append(f"Ollama: {exc}")
            else:
                return self._attach_batch_id(data)

        print("- Falling back to Python synthetic generator.")
        data = self.python.generate()
        return self._attach_batch_id(data)

    @staticmethod
    def _attach_batch_id(data: dict) -> dict:
        batch_id = f"BATCH-{random.randint(100000, 999999)}"
        data["batch_id"] = batch_id
        for record in data.get("records", []):
            record["batch_id"] = batch_id
        return data
