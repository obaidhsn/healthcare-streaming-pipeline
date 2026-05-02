import subprocess
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent

cmd = [
    sys.executable,
    "-m",
    "uvicorn",
    "dataset_generator.api:app",
    "--host", "0.0.0.0",
    "--port", "8002",
    "--reload",
]

print("Starting Data Generator API on http://localhost:8002")
print(f"Command: {' '.join(cmd)}")
subprocess.run(cmd, cwd=PROJECT_ROOT)
