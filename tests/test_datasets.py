"""Tests for dataset loading, strict CSV/JSON validation, and serialization."""

from __future__ import annotations

import json

from config import CATEGORIES
from datasets.manager import (
    load_sample_questions,
    parse_colab_export,
    parse_csv_bytes,
    parse_json_bytes,
    records_to_csv_bytes,
    records_to_json_bytes,
    validate_records,
)


def test_bundled_sample_has_30_plus_and_all_categories() -> None:
    records = load_sample_questions()
    assert len(records) >= 30
    found_categories = {r["category"] for r in records}
    for cat in CATEGORIES:
        assert cat in found_categories, f"Missing category: {cat}"


def test_csv_roundtrip_validation() -> None:
    records = load_sample_questions()
    csv_bytes = records_to_csv_bytes(records)
    result = parse_csv_bytes(csv_bytes)
    assert result.valid is True
    assert len(result.records) == len(records)


def test_json_roundtrip_validation() -> None:
    records = load_sample_questions()
    json_bytes = records_to_json_bytes(records)
    result = parse_json_bytes(json_bytes)
    assert result.valid is True
    assert len(result.records) == len(records)


def test_invalid_csv_missing_headers_rejected() -> None:
    bad_csv = b"foo,bar\n1,2\n"
    res = parse_csv_bytes(bad_csv)
    assert res.valid is False
    assert any("missing required column" in e.lower() for e in res.errors)


def test_empty_csv_rejected() -> None:
    res = parse_csv_bytes(b"   \n  ")
    assert res.valid is False


def test_empty_dataset_rejected() -> None:
    res = validate_records([])
    assert res.valid is False
    assert "empty" in res.errors[0].lower()


def test_duplicate_question_ids_rejected() -> None:
    row = {
        "question_id": "DUP-1",
        "category": "Mathematics",
        "prompt": "1+1?",
        "expected_answer": "2",
        "evaluation_method": "numeric",
        "difficulty": "Easy",
    }
    res = validate_records([row, dict(row)])
    assert res.valid is False
    assert any("duplicate" in e.lower() for e in res.errors)


def test_invalid_method_and_difficulty_rejected() -> None:
    row = {
        "question_id": "BAD-1",
        "category": "Mathematics",
        "prompt": "1+1?",
        "expected_answer": "2",
        "evaluation_method": "magic_judge",
        "difficulty": "Impossible",
    }
    res = validate_records([row])
    assert res.valid is False
    assert any("evaluation_method" in e for e in res.errors)
    assert any("difficulty" in e for e in res.errors)


def test_malformed_json_rejected() -> None:
    res = parse_json_bytes(b"{not valid json")
    assert res.valid is False
    assert "malformed json" in res.errors[0].lower()


def test_parse_colab_json_export() -> None:
    payload = {"run_name": "Test Colab", "is_mock": True, "responses": [{"question_id": "Q1", "provider": "mock"}]}
    parsed = parse_colab_export(json.dumps(payload).encode("utf-8"), "colab_eval_export.json")
    assert parsed["run_name"] == "Test Colab"
    assert len(parsed["responses"]) == 1


def test_sample_dataset_balanced_unique_and_non_empty() -> None:
    from collections import Counter

    records = load_sample_questions()
    assert len(records) == 36
    cat_counts = Counter(r["category"] for r in records)
    assert all(count == 6 for count in cat_counts.values())
    assert len({r["question_id"].lower() for r in records}) == 36
    assert len({r["prompt"].strip().lower() for r in records}) == 36
    # Ensure INST-002 no longer leaks the exact answer in its prompt
    inst2 = next(r for r in records if r["question_id"] == "INST-002")
    assert "red, green, and blue" not in inst2["prompt"].lower()


def test_case_insensitive_duplicate_id_rejected() -> None:
    base = {
        "question_id": "GK-001",
        "category": "General knowledge",
        "prompt": "Prompt A",
        "expected_answer": "Ans A",
        "evaluation_method": "exact_match",
        "difficulty": "Easy",
    }
    dup = {**base, "question_id": "gk-001", "prompt": "Prompt B"}
    res = validate_records([base, dup])
    assert res.valid is False
    assert any("case-insensitive" in e.lower() for e in res.errors)


def test_duplicate_prompt_emits_warning_not_error() -> None:
    r1 = {
        "question_id": "Q1",
        "category": "General knowledge",
        "prompt": "What is 2 + 2?",
        "expected_answer": "4",
        "evaluation_method": "numeric",
        "difficulty": "Easy",
    }
    r2 = {**r1, "question_id": "Q2", "prompt": "what is  2 + 2?"}
    res = validate_records([r1, r2])
    assert res.valid is True
    assert any("duplicate prompt" in w.lower() for w in res.warnings)


def test_csv_extra_unheaded_column_rejected() -> None:
    bad = (
        b"question_id,category,prompt,expected_answer,evaluation_method,difficulty\n"
        b"Q1,Mathematics,1+1?,2,numeric,Easy,EXTRA_VALUE\n"
    )
    res = parse_csv_bytes(bad)
    assert res.valid is False
    assert any("extra unheaded" in e.lower() for e in res.errors)


def test_non_utf8_csv_and_colab_errors_rejected() -> None:
    import pytest

    res = parse_csv_bytes(b"\xff\xfe\x00invalid")
    assert res.valid is False
    assert any("encoding" in e.lower() for e in res.errors)

    with pytest.raises(ValueError, match="empty"):
        parse_colab_export(b"   ", "empty.csv")

    with pytest.raises(ValueError, match="Malformed Colab JSON"):
        parse_colab_export(b"{broken", "bad.json")


def test_records_to_dataframe_canonical_columns() -> None:
    from datasets.manager import REQUIRED_COLUMNS, records_to_dataframe

    empty_df = records_to_dataframe([])
    assert list(empty_df.columns) == list(REQUIRED_COLUMNS)
    assert empty_df.empty

    df = records_to_dataframe(load_sample_questions())
    assert list(df.columns) == list(REQUIRED_COLUMNS)
    assert len(df) == 36


def test_column_aliases_accepted_on_csv_upload() -> None:
    aliased = (
        b"id,category,input_prompt,reference_answer,method,level\n"
        b"A-1,Mathematics,Compute 3+4,7,numeric,easy\n"
    )
    res = parse_csv_bytes(aliased)
    assert res.valid is True
    assert res.records[0]["question_id"] == "A-1"
    assert res.records[0]["difficulty"] == "Easy"
