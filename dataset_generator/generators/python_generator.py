"""Pure-Python (Faker) healthcare data generator."""
from dataset_generator.python_synthetic_dataset import generate_batch


class PythonGenerator:
    """Generates synthetic healthcare data using Python / Faker."""

    def generate(self) -> dict:
        return generate_batch()
