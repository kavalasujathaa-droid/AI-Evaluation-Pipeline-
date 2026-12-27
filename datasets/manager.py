"""Dataset loading, strict validation, CRUD helpers, and CSV/JSON export."""

from __future__ import annotations

import csv
import io
import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    import pandas as pd

from config import CATEGORIES, DATASETS_DIR, DIFFICULTY_LEVELS, EVALUATION_METHODS

REQUIRED_COLUMNS = (
    "question_id",
    "category",
    "prompt",
    "expected_answer",
    "evaluation_method",
    "difficulty",
)

SAMPLE_JSON_PATH = DATASETS_DIR / "sample_questions.json"
SAMPLE_CSV_PATH = DATASETS_DIR / "sample_questions.csv"

MAX_UPLOAD_ROWS = 1000
MAX_UPLOAD_BYTES = 5 * 1024 * 1024  # 5 MB

MINIMUM_COLUMNS = (
    "prompt",
    "expected_answer",
)

# Friendly aliases accepted during upload normalization
_COLUMN_ALIASES: dict[str, str] = {
    "id": "question_id",
    "question id": "question_id",
    "qid": "question_id",
    "input_prompt": "prompt",
    "input prompt": "prompt",
    "input": "prompt",
    "question": "prompt",
    "expected": "expected_answer",
    "expected answer": "expected_answer",
    "reference_answer": "expected_answer",
    "reference answer": "expected_answer",
    "answer": "expected_answer",
    "method": "evaluation_method",
    "evaluation method": "evaluation_method",
    "eval_method": "evaluation_method",
    "difficulty level": "difficulty",
    "level": "difficulty",
    "accepted": "accepted_answers",
    "alternatives": "accepted_answers",
    "accepted_alternatives": "accepted_answers",
    "tolerance": "numeric_tolerance",
}

_CATEGORY_LOOKUP = {c.lower(): c for c in CATEGORIES}
_METHOD_LOOKUP = {m.lower(): m for m in EVALUATION_METHODS}
_DIFFICULTY_LOOKUP = {d.lower(): d for d in DIFFICULTY_LEVELS}


@dataclass
class ValidationResult:
    """Result of validating an imported or edited dataset."""

    valid: bool
    records: list[dict[str, Any]] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)


def _normalize_row_keys(raw_row: dict[str, Any]) -> dict[str, Any]:
    normalized: dict[str, Any] = {}
    for key, val in raw_row.items():
        clean_key = str(key).strip().lower()
        canonical = _COLUMN_ALIASES.get(clean_key, clean_key)
        normalized[canonical] = val
    return normalized


def validate_records(rows: Any, *, allow_empty_expected: bool = False) -> ValidationResult:
    """Validate a list of question dicts against the pipeline schema."""
    errors: list[str] = []
    warnings: list[str] = []

    if not isinstance(rows, list):
        return ValidationResult(
            valid=False,
            errors=["Dataset must be a JSON list of objects or a valid CSV table."],
        )

    if len(rows) == 0:
        return ValidationResult(
            valid=False,
            errors=["Dataset is empty. Provide at least one valid test question."],
        )

    if len(rows) > MAX_UPLOAD_ROWS:
        return ValidationResult(
            valid=False,
            errors=[f"Dataset has {len(rows)} rows, exceeding the {MAX_UPLOAD_ROWS}-row lightweight limit."],
        )

    cleaned: list[dict[str, Any]] = []
    seen_ids: set[str] = set()
    seen_prompts: dict[str, str] = {}

    for idx, raw in enumerate(rows, start=1):
        if not isinstance(raw, dict):
            errors.append(f"Row {idx}: Expected an object/dictionary, got {type(raw).__name__}.")
            continue

        if None in raw:
            errors.append(f"Row {idx}: Extra unheaded column(s) detected. Check CSV commas and quoting.")
            continue

        row = _normalize_row_keys(raw)
        if allow_empty_expected and "expected_answer" not in row:
            row["expected_answer"] = ""
        missing_min = [col for col in MINIMUM_COLUMNS if col not in row]
        if missing_min:
            errors.append(f"Row {idx}: Missing required field(s): {', '.join(missing_min)}.")
            continue

        row_valid = True
        raw_qid = str(row.get("question_id", "") or "").strip()
        qid = raw_qid if raw_qid else f"Q-{idx:03d}"
        category_raw = str(row.get("category", "") or "").strip() or "General knowledge"
        prompt = str(row.get("prompt", "") or "").strip()
        expected = str(row.get("expected_answer", "") or "").strip()
        method_raw = str(row.get("evaluation_method", "") or "").strip().lower() or "auto"
        diff_raw = str(row.get("difficulty", "") or "").strip().lower() or "medium"

        qid_key = qid.lower()
        if not qid:
            errors.append(f"Row {idx}: 'question_id' cannot be empty.")
            row_valid = False
        elif qid_key in seen_ids:
            errors.append(f"Row {idx}: Duplicate question_id '{qid}' (case-insensitive).")
            row_valid = False
        else:
            seen_ids.add(qid_key)

        if not prompt:
            errors.append(f"Row {idx} ({qid or 'no-id'}): 'prompt' cannot be empty.")
            row_valid = False
        else:
            norm_prompt = " ".join(prompt.lower().split())
            if norm_prompt in seen_prompts:
                warnings.append(
                    f"Row {idx} ({qid}): Duplicate prompt text also used by '{seen_prompts[norm_prompt]}'."
                )
            else:
                seen_prompts[norm_prompt] = qid or f"Row {idx}"

        if not expected and not allow_empty_expected:
            errors.append(f"Row {idx} ({qid or 'no-id'}): 'expected_answer' cannot be empty.")
            row_valid = False

        category = _CATEGORY_LOOKUP.get(category_raw.lower())
        if not category:
            if not category_raw:
                errors.append(f"Row {idx} ({qid or 'no-id'}): 'category' cannot be empty.")
                row_valid = False
            else:
                # Allow custom categories with a warning so user-uploaded datasets remain flexible
                category = category_raw
                warnings.append(
                    f"Row {idx} ({qid}): Custom category '{category_raw}' is not one of the 6 standard categories."
                )

        method = _METHOD_LOOKUP.get(method_raw)
        if not method:
            errors.append(
                f"Row {idx} ({qid or 'no-id'}): Invalid evaluation_method '{row.get('evaluation_method')}'. "
                f"Allowed: {', '.join(EVALUATION_METHODS)}."
            )
            row_valid = False

        difficulty = _DIFFICULTY_LOOKUP.get(diff_raw)
        if not difficulty:
            errors.append(
                f"Row {idx} ({qid or 'no-id'}): Invalid difficulty '{row.get('difficulty')}'. "
                f"Allowed: {', '.join(DIFFICULTY_LEVELS)}."
            )
            row_valid = False

        if row_valid and not errors:
            metadata_raw = row.get("metadata_json") or row.get("metadata") or {}
            if isinstance(metadata_raw, str):
                try:
                    metadata = json.loads(metadata_raw) if metadata_raw.strip() else {}
                except json.JSONDecodeError:
                    metadata = {}
            elif isinstance(metadata_raw, dict):
                metadata = dict(metadata_raw)
            else:
                metadata = {}

            for opt_key in ("accepted_answers", "keywords", "numeric_tolerance"):
                val = row.get(opt_key)
                if val not in (None, ""):
                    if opt_key == "numeric_tolerance":
                        try:
                            metadata[opt_key] = float(val)
                        except (TypeError, ValueError):
                            errors.append(f"Row {idx} ({qid}): Invalid numeric_tolerance '{val}'.")
                            row_valid = False
                    else:
                        metadata[opt_key] = val

            if row_valid and not errors:
                cleaned.append(
                    {
                        "question_id": qid,
                        "category": category,
                        "prompt": prompt,
                        "expected_answer": expected,
                        "evaluation_method": method,
                        "difficulty": difficulty,
                        "metadata": metadata,
                    }
                )

    if errors:
        return ValidationResult(valid=False, records=[], errors=errors[:30], warnings=warnings[:20])

    return ValidationResult(valid=True, records=cleaned, errors=[], warnings=warnings[:20])


def parse_csv_bytes(data: bytes) -> ValidationResult:
    """Parse and strictly validate uploaded CSV file bytes."""
    if not data or not data.strip():
        return ValidationResult(valid=False, errors=["Uploaded CSV file is empty."])
    if len(data) > MAX_UPLOAD_BYTES:
        return ValidationResult(valid=False, errors=["Uploaded CSV exceeds the 5 MB limit."])

    try:
        text = data.decode("utf-8-sig")
    except UnicodeDecodeError:
        return ValidationResult(
            valid=False,
            errors=["CSV encoding error. Save the file as UTF-8 and upload again."],
        )

    try:
        reader = csv.DictReader(io.StringIO(text))
        if not reader.fieldnames:
            return ValidationResult(valid=False, errors=["CSV file is missing a header row."])

        normalized_headers = [
            _COLUMN_ALIASES.get(str(h).strip().lower(), str(h).strip().lower())
            for h in reader.fieldnames
        ]
        missing_headers = [c for c in MINIMUM_COLUMNS if c not in normalized_headers]
        if missing_headers:
            return ValidationResult(
                valid=False,
                errors=[
                    f"CSV is missing required column(s): {', '.join(missing_headers)}. "
                    "Minimum required: question (or prompt) and expected_answer (or answer)."
                ],
            )

        rows = [row for row in reader if any(str(v or "").strip() for v in row.values())]
    except csv.Error as exc:
        return ValidationResult(valid=False, errors=[f"Malformed CSV file: {exc}"])

    return validate_records(rows)


def parse_json_bytes(data: bytes) -> ValidationResult:
    """Parse and strictly validate uploaded JSON file bytes."""
    if not data or not data.strip():
        return ValidationResult(valid=False, errors=["Uploaded JSON file is empty."])
    if len(data) > MAX_UPLOAD_BYTES:
        return ValidationResult(valid=False, errors=["Uploaded JSON exceeds the 5 MB limit."])

    try:
        text = data.decode("utf-8-sig")
    except UnicodeDecodeError:
        return ValidationResult(
            valid=False,
            errors=["JSON encoding error. Save the file as UTF-8 and upload again."],
        )

    try:
        payload = json.loads(text)
    except json.JSONDecodeError as exc:
        return ValidationResult(valid=False, errors=[f"Malformed JSON file: {exc}"])

    if isinstance(payload, dict):
        if "questions" in payload and isinstance(payload["questions"], list):
            payload = payload["questions"]
        else:
            return ValidationResult(
                valid=False,
                errors=["JSON object must contain a 'questions' list, or the root must be a list of questions."],
            )

    return validate_records(payload)


def load_sample_questions(path: Path = SAMPLE_JSON_PATH) -> list[dict[str, Any]]:
    """Load and validate the bundled sample dataset."""
    result = parse_json_bytes(path.read_bytes())
    if not result.valid:
        raise ValueError(f"Bundled sample dataset is invalid: {result.errors}")
    return result.records


def sanitize_csv_cell(value: Any) -> Any:
    """Neutralize spreadsheet formula injection (CWE-1236) on CSV export.

    Prefixes strings beginning with =, +, @, tab, CR, or non-numeric '-' with a
    single quote so Excel/Sheets treat them strictly as text.
    """
    if not isinstance(value, str):
        return value
    if not value:
        return value
    first = value[0]
    if first in ("=", "+", "@", "\t", "\r"):
        return "'" + value
    if first == "-":
        try:
            float(value.replace(",", ""))
            return value
        except ValueError:
            return "'" + value
    return value


def records_to_csv_bytes(records: list[dict[str, Any]]) -> bytes:
    """Serialize question records into UTF-8 CSV bytes with formula-injection protection."""
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=list(REQUIRED_COLUMNS), extrasaction="ignore")
    writer.writeheader()
    for row in records:
        writer.writerow({k: sanitize_csv_cell(row.get(k, "")) for k in REQUIRED_COLUMNS})
    return buf.getvalue().encode("utf-8")


def records_to_json_bytes(records: list[dict[str, Any]]) -> bytes:
    """Serialize question records into pretty UTF-8 JSON bytes."""
    clean = [
        {k: row.get(k, "") for k in REQUIRED_COLUMNS}
        for row in records
    ]
    return json.dumps(clean, indent=2, ensure_ascii=False).encode("utf-8")


def records_to_dataframe(records: list[dict[str, Any]]) -> pd.DataFrame:
    """Convert records into a tidy Pandas DataFrame with canonical columns."""
    import pandas as pd

    if not records:
        return pd.DataFrame(columns=list(REQUIRED_COLUMNS))
    df = pd.DataFrame(records)
    for col in REQUIRED_COLUMNS:
        if col not in df.columns:
            df[col] = ""
    return df[list(REQUIRED_COLUMNS)]


def generate_sample_csv(
    json_path: Path = SAMPLE_JSON_PATH,
    csv_path: Path = SAMPLE_CSV_PATH,
) -> Path:
    """Generate the companion sample CSV directly from the authoritative JSON."""
    records = load_sample_questions(json_path)
    csv_path.write_bytes(records_to_csv_bytes(records))
    return csv_path


def parse_colab_export(data: bytes, filename: str = "") -> dict[str, Any]:
    """Parse an exported evaluation JSON/CSV from the Google Colab notebook."""
    if not data or not data.strip():
        raise ValueError("Uploaded Colab export file is empty.")
    if len(data) > MAX_UPLOAD_BYTES:
        raise ValueError("Uploaded Colab export exceeds the 5 MB limit.")

    lower = filename.lower()
    try:
        text = data.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise ValueError("Colab export must be UTF-8 encoded.") from exc

    if lower.endswith(".json") or text.lstrip().startswith(("{", "[")):
        try:
            payload = json.loads(text)
        except json.JSONDecodeError as exc:
            raise ValueError(f"Malformed Colab JSON export: {exc}") from exc
        if isinstance(payload, dict) and "responses" in payload:
            return payload
        if isinstance(payload, list):
            return {"run_name": "Colab Imported Run", "is_mock": False, "responses": payload}
        raise ValueError("Colab JSON must be an export object with 'responses' or a list of response objects.")

    reader = csv.DictReader(io.StringIO(text))
    rows = [dict(r) for r in reader if any(str(v or "").strip() for v in r.values())]
    if not rows:
        raise ValueError("Colab CSV export is empty.")
    return {"run_name": "Colab Imported Run", "is_mock": False, "responses": rows}
