from __future__ import annotations

import csv
import json
import logging
import os
import sys
import textwrap
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import requests

try:
    from dotenv import load_dotenv
except ImportError as exc:
    raise SystemExit(
        "Missing dependency 'python-dotenv'. Install dependencies with: "
        "pip install python-dotenv requests"
    ) from exc


# Editable configuration
TOTAL_BATCHES = 5
ROWS_PER_BATCH = 10
OUTPUT_DIR = "../Data"

BASE_PROMPT = """
Generate a synthetic grocery dataset with exactly 10 rows.

Return only a JSON array of objects with these exact keys:
- eventid
- date
- item
- quantity
- totalprice

Rules:
- eventid must be unique in every row.
- date must use YYYY-MM-DD format.
- item must be a realistic grocery product name.
- quantity must be a positive integer.
- totalprice must be a positive number.
- Do not include markdown, explanations, headings, or extra text.
- Do not return any keys other than the 5 listed above.
"""


GEMINI_MODEL = "gemini-2.5-flash"
REQUEST_TIMEOUT_SECONDS = 120
MAX_OUTPUT_TOKENS = 4096
TEMPERATURE = 0.7


PROJECT_ROOT = Path(__file__).resolve().parents[1]
SCRIPT_DIR = Path(__file__).resolve().parent
OUTPUT_PATH = SCRIPT_DIR / OUTPUT_DIR
ENV_PATH = PROJECT_ROOT / ".env"
GIT_LOGS_PATH = PROJECT_ROOT / ".git" / "logs"
PROJECT_LOGS_PATH = PROJECT_ROOT / "logs"
GIT_APP_LOG_PATH = GIT_LOGS_PATH / "synthetic_data_generator.log"
PROJECT_APP_LOG_PATH = PROJECT_LOGS_PATH / "synthetic_data_generator.log"
PLACEHOLDER_MARKERS = (
    "REPLACE_THIS_PROMPT",
    "TODO",
    "ADD YOUR PROMPT",
    "WRITE YOUR PROMPT",
)
LOGGER = logging.getLogger("synthetic_data_generator")


class ProviderRequestError(RuntimeError):
    """Raised when a provider fails at the HTTP or transport layer."""


@dataclass
class ProviderResponse:
    provider: str
    raw_body: str
    generated_text: str
    status_code: int


def main() -> int:
    configure_logging()
    LOGGER.info("Starting synthetic dataset generation run.")
    validate_prompt()
    config = load_runtime_config()
    ensure_output_directories()
    clear_previous_outputs()

    locked_header: list[str] | None = None
    csv_batches = 0
    invalid_batches = 0

    for batch_number in range(1, TOTAL_BATCHES + 1):
        prompt = build_batch_prompt(batch_number)

        try:
            response = call_gemini(prompt, config["GEMINI_API_KEY"])
        except ProviderRequestError as gemini_error:
            LOGGER.warning(
                f"[batch {batch_number:03d}] Gemini transport/HTTP failure: "
                f"{gemini_error}. Falling back to Ollama."
            )
            try:
                response = call_ollama(
                    prompt,
                    config["OLLAMA_MODEL"],
                    config["OLLAMA_BASE_URL"],
                )
            except ProviderRequestError as ollama_error:
                LOGGER.error(
                    f"[batch {batch_number:03d}] Ollama transport/HTTP failure: "
                    f"{ollama_error}. Stopping run."
                )
                return 1

        wrote_csv, locked_header = handle_successful_response(
            batch_number=batch_number,
            response=response,
            locked_header=locked_header,
        )
        if wrote_csv:
            csv_batches += 1
        else:
            invalid_batches += 1

    LOGGER.info(
        f"Run completed. CSV batches: {csv_batches}, invalid batches: {invalid_batches}, "
        f"total attempted: {TOTAL_BATCHES}."
    )
    return 0


def configure_logging() -> None:
    if LOGGER.handlers:
        return

    GIT_LOGS_PATH.mkdir(parents=True, exist_ok=True)
    PROJECT_LOGS_PATH.mkdir(parents=True, exist_ok=True)

    LOGGER.setLevel(logging.INFO)
    LOGGER.propagate = False

    formatter = logging.Formatter(
        fmt="%(asctime)s | %(levelname)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(logging.INFO)
    console_handler.setFormatter(formatter)

    git_file_handler = logging.FileHandler(GIT_APP_LOG_PATH, mode="a", encoding="utf-8")
    git_file_handler.setLevel(logging.INFO)
    git_file_handler.setFormatter(formatter)

    project_file_handler = logging.FileHandler(
        PROJECT_APP_LOG_PATH,
        mode="a",
        encoding="utf-8",
    )
    project_file_handler.setLevel(logging.INFO)
    project_file_handler.setFormatter(formatter)

    LOGGER.addHandler(console_handler)
    LOGGER.addHandler(git_file_handler)
    LOGGER.addHandler(project_file_handler)


def fail_fast(message: str) -> None:
    LOGGER.error(message)
    raise SystemExit(message)


def validate_prompt() -> None:
    prompt = BASE_PROMPT.strip()
    if not prompt:
        fail_fast("BASE_PROMPT is empty. Add your dataset prompt before running.")

    prompt_upper = prompt.upper()
    if any(marker in prompt_upper for marker in PLACEHOLDER_MARKERS):
        fail_fast(
            "BASE_PROMPT still contains placeholder text. Replace it with your dataset prompt."
        )


def load_runtime_config() -> dict[str, str]:
    if not ENV_PATH.exists():
        fail_fast(
            f"Missing .env file at {ENV_PATH}. Create it with GEMINI_API_KEY, "
            "OLLAMA_MODEL, and OLLAMA_BASE_URL."
        )

    load_dotenv(ENV_PATH)

    required_keys = ("GEMINI_API_KEY", "OLLAMA_MODEL", "OLLAMA_BASE_URL")
    values = {key: os.getenv(key, "").strip() for key in required_keys}
    missing = [key for key, value in values.items() if not value]
    if missing:
        missing_text = ", ".join(missing)
        fail_fast(f"Missing required environment values in .env: {missing_text}")

    return values


def ensure_output_directories() -> None:
    OUTPUT_PATH.mkdir(parents=True, exist_ok=True)


def clear_previous_outputs() -> None:
    for path in OUTPUT_PATH.glob("batch_*.csv"):
        path.unlink(missing_ok=True)


def build_batch_prompt(batch_number: int) -> str:
    instructions = f"""
    Batch requirements:
    - This is batch {batch_number} of {TOTAL_BATCHES}.
    - Generate exactly {ROWS_PER_BATCH} rows.
    - Return only a JSON array.
    - The top-level response must be an array, never a single object.
    - Every item must be a flat JSON object.
    - Do not wrap the JSON in markdown fences.
    """
    return textwrap.dedent(
        f"""
        {BASE_PROMPT.strip()}

        {instructions.strip()}
        """
    ).strip()


def call_gemini(prompt: str, api_key: str) -> ProviderResponse:
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{GEMINI_MODEL}:generateContent"
    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {
            "temperature": TEMPERATURE,
            "maxOutputTokens": MAX_OUTPUT_TOKENS,
            "responseMimeType": "application/json",
        },
    }
    headers = {
        "Content-Type": "application/json",
        "x-goog-api-key": api_key,
    }

    response = post_json(
        provider_name="Gemini",
        url=url,
        headers=headers,
        payload=payload,
    )
    generated_text = extract_gemini_text(response)
    return ProviderResponse(
        provider="gemini",
        raw_body=response.text,
        generated_text=generated_text,
        status_code=response.status_code,
    )


def call_ollama(prompt: str, model_name: str, base_url: str) -> ProviderResponse:
    url = build_ollama_api_url(base_url, "generate")
    payload = {
        "model": model_name,
        "prompt": prompt,
        "stream": False,
        "format": build_dataset_json_schema(),
        "options": {
            "temperature": TEMPERATURE,
            "num_predict": MAX_OUTPUT_TOKENS,
        },
    }
    headers = {"Content-Type": "application/json"}

    response = post_json(
        provider_name="Ollama",
        url=url,
        headers=headers,
        payload=payload,
    )
    generated_text = extract_ollama_text(response)
    return ProviderResponse(
        provider="ollama",
        raw_body=response.text,
        generated_text=generated_text,
        status_code=response.status_code,
    )


def build_ollama_api_url(base_url: str, path: str) -> str:
    normalized = base_url.strip().rstrip("/")
    if not normalized:
        raise ProviderRequestError("OLLAMA_BASE_URL is empty.")

    api_root = normalized if normalized.endswith("/api") else f"{normalized}/api"
    return f"{api_root}/{path.lstrip('/')}"


def build_dataset_json_schema() -> dict[str, Any]:
    return {
        "type": "array",
        "minItems": ROWS_PER_BATCH,
        "maxItems": ROWS_PER_BATCH,
        "items": {
            "type": "object",
            "properties": {
                "eventid": {"type": ["string", "integer"]},
                "date": {"type": "string"},
                "item": {"type": "string"},
                "quantity": {"type": ["integer", "string"]},
                "totalprice": {"type": ["number", "integer", "string"]},
            },
            "required": ["eventid", "date", "item", "quantity", "totalprice"],
            "additionalProperties": False,
        },
    }


def post_json(
    provider_name: str,
    url: str,
    headers: dict[str, str],
    payload: dict[str, Any],
) -> requests.Response:
    try:
        response = requests.post(
            url,
            headers=headers,
            json=payload,
            timeout=REQUEST_TIMEOUT_SECONDS,
        )
    except (requests.Timeout, requests.ConnectionError) as exc:
        raise ProviderRequestError(f"{provider_name} request failed: {exc}") from exc
    except requests.RequestException as exc:
        raise ProviderRequestError(f"{provider_name} request failed: {exc}") from exc

    if not response.ok:
        detail = response.text.strip()
        if len(detail) > 300:
            detail = f"{detail[:300]}..."
        raise ProviderRequestError(
            f"{provider_name} returned HTTP {response.status_code}"
            + (f" with body: {detail}" if detail else "")
        )

    return response


def extract_gemini_text(response: requests.Response) -> str:
    try:
        data = response.json()
    except ValueError:
        return ""

    candidates = data.get("candidates", [])
    if not isinstance(candidates, list):
        return ""

    parts_text: list[str] = []
    for candidate in candidates:
        content = candidate.get("content", {})
        parts = content.get("parts", [])
        if not isinstance(parts, list):
            continue
        for part in parts:
            text = part.get("text")
            if isinstance(text, str):
                parts_text.append(text)

    return "\n".join(part for part in parts_text if part).strip()


def extract_ollama_text(response: requests.Response) -> str:
    try:
        data = response.json()
    except ValueError:
        return response.text.strip()

    if isinstance(data, dict):
        text = data.get("response")
        if isinstance(text, str):
            return text.strip()

    return ""


def handle_successful_response(
    batch_number: int,
    response: ProviderResponse,
    locked_header: list[str] | None,
) -> tuple[bool, list[str] | None]:
    candidate_content = response.generated_text.strip() or response.raw_body.strip()
    rows, reason = parse_rows_for_csv(candidate_content)

    if rows is None:
        LOGGER.warning(
            f"[batch {batch_number:03d}] {response.provider}: skipped batch because the response "
            "could not be converted to CSV."
        )
        if reason:
            LOGGER.warning(
                f"[batch {batch_number:03d}] Skip reason: {reason}"
            )
        return False, locked_header

    header, header_error = validate_rows_against_header(rows, locked_header)
    if header_error:
        LOGGER.warning(
            f"[batch {batch_number:03d}] {response.provider}: skipped batch because the "
            "parsed rows did not match the expected batch shape."
        )
        LOGGER.warning(
            f"[batch {batch_number:03d}] Skip reason: {header_error}"
        )
        return False, locked_header

    csv_path = OUTPUT_PATH / f"batch_{batch_number:03d}.csv"
    write_csv(csv_path, rows, header)
    LOGGER.info(
        f"[batch {batch_number:03d}] {response.provider}: wrote CSV ({len(rows)} rows) -> {csv_path}"
    )
    return True, header


def parse_rows_for_csv(content: str) -> tuple[list[dict[str, Any]] | None, str]:
    cleaned = strip_code_fences(content)
    if not cleaned:
        return None, "Provider response body was empty."

    try:
        parsed = json.loads(cleaned)
    except json.JSONDecodeError as exc:
        ndjson_rows, ndjson_error = parse_ndjson_rows(cleaned)
        if ndjson_rows is None:
            return None, f"Response is not valid JSON: {exc.msg}"
        return ndjson_rows, ndjson_error

    if not isinstance(parsed, list):
        return None, "Expected a JSON array."
    if not parsed:
        return None, "JSON array is empty."

    rows: list[dict[str, Any]] = []
    for index, item in enumerate(parsed, start=1):
        if not isinstance(item, dict):
            return None, f"Item {index} is not a JSON object."

        for key, value in item.items():
            if not isinstance(key, str):
                return None, f"Item {index} contains a non-string key."
            if isinstance(value, (dict, list)):
                return None, f"Item {index} contains nested data under '{key}'."

        rows.append(item)

    return rows, ""


def parse_ndjson_rows(content: str) -> tuple[list[dict[str, Any]] | None, str]:
    lines = [line.strip() for line in content.splitlines() if line.strip()]
    if not lines:
        return None, "Provider response body was empty."

    rows: list[dict[str, Any]] = []
    for index, line in enumerate(lines, start=1):
        try:
            item = json.loads(line)
        except json.JSONDecodeError:
            return None, f"Line {index} is not valid JSON."

        if not isinstance(item, dict):
            return None, f"Line {index} is not a JSON object."

        for key, value in item.items():
            if not isinstance(key, str):
                return None, f"Line {index} contains a non-string key."
            if isinstance(value, (dict, list)):
                return None, f"Line {index} contains nested data under '{key}'."

        rows.append(item)

    return rows, ""


def validate_rows_against_header(
    rows: list[dict[str, Any]],
    locked_header: list[str] | None,
) -> tuple[list[str], str]:
    if len(rows) != ROWS_PER_BATCH:
        return locked_header or list(rows[0].keys()), (
            f"Expected {ROWS_PER_BATCH} rows but received {len(rows)}."
        )

    first_row_keys = list(rows[0].keys())
    header = locked_header or first_row_keys
    expected_keys = set(header)

    for index, row in enumerate(rows, start=1):
        row_keys = set(row.keys())
        if row_keys != expected_keys:
            missing = sorted(expected_keys - row_keys)
            extra = sorted(row_keys - expected_keys)
            details = []
            if missing:
                details.append(f"missing keys: {', '.join(missing)}")
            if extra:
                details.append(f"extra keys: {', '.join(extra)}")
            return header, f"Row {index} schema mismatch ({'; '.join(details)})."

    return header, ""


def write_csv(path: Path, rows: list[dict[str, Any]], header: list[str]) -> None:
    with path.open("w", newline="", encoding="utf-8") as csv_file:
        writer = csv.DictWriter(csv_file, fieldnames=header)
        writer.writeheader()
        for row in rows:
            writer.writerow({key: row.get(key) for key in header})


def strip_code_fences(content: str) -> str:
    stripped = content.strip()
    if not stripped.startswith("```"):
        return stripped

    lines = stripped.splitlines()
    if len(lines) < 3 or not lines[-1].strip().startswith("```"):
        return stripped

    return "\n".join(lines[1:-1]).strip()


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except KeyboardInterrupt:
        configure_logging()
        LOGGER.warning("Run interrupted by user.")
        raise SystemExit(130)
