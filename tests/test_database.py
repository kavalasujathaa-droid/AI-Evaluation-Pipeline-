"""Database schema, CRUD, security, cascade delete, and export tests."""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path

import pytest

from database.repository import EvalRepository
from evaluation.scorers import score_response
from providers.base import ProviderResponse


def test_database_has_all_7_tables_and_no_secret_columns(tmp_path: Path) -> None:
    db_file = tmp_path / "test_eval.db"
    repo = EvalRepository(db_file)
    repo.seed_defaults()

    with sqlite3.connect(db_file) as conn:
        tables = {
            r[0]
            for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()
        }
        expected_tables = {
            "models",
            "datasets",
            "test_questions",
            "evaluation_runs",
            "ai_responses",
            "evaluation_scores",
            "error_logs",
        }
        assert expected_tables.issubset(tables)

        for tbl in expected_tables:
            cols = [r[1].lower() for r in conn.execute(f"PRAGMA table_info({tbl})").fetchall()]
            assert not any("api_key" in c or "secret" in c or "password" in c for c in cols)


def test_dataset_question_crud_and_cascade_delete(tmp_path: Path) -> None:
    repo = EvalRepository(tmp_path / "crud.db")
    ds_id = repo.create_dataset(
        name="Temp Set",
        description="Unit test",
        source_type="custom",
        questions=[
            {
                "question_id": "Q1",
                "category": "Mathematics",
                "prompt": "2+2?",
                "expected_answer": "4",
                "evaluation_method": "numeric",
                "difficulty": "Easy",
            }
        ],
    )
    assert len(repo.get_dataset_questions(ds_id)) == 1
    repo.add_question(
        ds_id,
        {
            "question_id": "Q2",
            "category": "General knowledge",
            "prompt": "Color of sky?",
            "expected_answer": "blue",
            "evaluation_method": "keyword",
            "difficulty": "Easy",
        },
    )
    qs = repo.get_dataset_questions(ds_id)
    assert len(qs) == 2

    repo.update_question(qs[0]["id"], {**qs[0], "expected_answer": "4.0"})
    assert repo.get_dataset_questions(ds_id)[0]["expected_answer"] == "4.0"

    repo.delete_question(qs[1]["id"])
    assert len(repo.get_dataset_questions(ds_id)) == 1

    repo.delete_dataset(ds_id)
    assert repo.list_datasets() == []


def test_manual_review_and_run_delete_cascade(tmp_path: Path) -> None:
    repo = EvalRepository(tmp_path / "review.db")
    run_id = repo.create_run(
        run_name="Review Test",
        dataset_id=None,
        dataset_name="Temp",
        is_mock=True,
        evaluator_version="1.0.0",
        settings={},
        weights={},
        total_questions=1,
    )
    q = {
        "question_id": "MR-1",
        "category": "Text summarization",
        "prompt": "Summarize.",
        "expected_answer": "Good summary.",
        "evaluation_method": "manual_review",
    }
    resp = ProviderResponse(provider="mock", model_id="mock-alpha-v1", text="Summary text", success=True, is_mock=True, latency_ms=100.0)
    sc = score_response(q["expected_answer"], resp.text, "manual_review")
    resp_id = repo.save_response_and_score(run_id=run_id, model_db_id=None, question=q, response=resp, score=sc)
    repo.finalize_run(run_id=run_id, status="completed", completed_requests=1, failed_requests=0, avg_score=None, avg_latency_ms=100.0)

    repo.update_manual_review(resp_id, 0.85, "Clear and concise")
    rows = repo.get_run_results([run_id])
    assert rows[0]["manual_score"] == 0.85
    assert rows[0]["final_score"] == 0.85

    exported = json.loads(repo.export_run_json([run_id]).decode("utf-8"))
    assert exported["run_count"] == 1
    assert exported["responses"][0]["manual_notes"] == "Clear and concise"

    repo.delete_run(run_id)
    assert repo.get_run_results([run_id]) == []


def test_database_error_on_corrupted_file(tmp_path: Path) -> None:
    bad_db = tmp_path / "corrupt.db"
    bad_db.write_bytes(b"not a valid sqlite database")
    with pytest.raises(sqlite3.DatabaseError):
        EvalRepository(bad_db)


def test_backup_restore_and_integrity_check(tmp_path: Path) -> None:
    db_file = tmp_path / "live.db"
    backup_file = tmp_path / "backups" / "live_bak.db"
    repo = EvalRepository(db_file)
    repo.seed_defaults()

    check = repo.check_integrity()
    assert check["ok"] is True
    assert check["schema_version"] >= 1
    assert check["foreign_key_issues"] == []

    # Create a run, back up, delete run, restore backup -> run is back!
    run_id = repo.create_run(
        run_name="Persist Me",
        dataset_id=None,
        dataset_name="Sample",
        is_mock=True,
        evaluator_version="1.1.0",
        settings={},
        weights={},
        total_questions=1,
    )
    repo.backup_database(backup_file)
    repo.delete_run(run_id)
    assert repo.list_runs() == []

    repo.restore_database(backup_file)
    restored = repo.list_runs()
    assert len(restored) == 1
    assert restored[0]["run_name"] == "Persist Me"

    # Reject restoring a corrupted file without overwriting live DB
    bad_bak = tmp_path / "bad_bak.db"
    bad_bak.write_bytes(b"corrupted bytes")
    with pytest.raises(sqlite3.DatabaseError):
        repo.restore_database(bad_bak)
    assert len(repo.list_runs()) == 1


def test_failed_responses_do_not_distort_avg_score_or_leaderboard(tmp_path: Path) -> None:
    repo = EvalRepository(tmp_path / "metrics.db")
    run_id = repo.create_run(
        run_name="Failure Isolation",
        dataset_id=None,
        dataset_name="Set",
        is_mock=False,
        evaluator_version="1.1.0",
        settings={},
        weights={},
        total_questions=3,
    )
    # 1 perfect success (1.0), 1 failed (0.0), 1 unreviewed manual_review (None)
    items = [
        ({"question_id": "Q1", "category": "GK", "prompt": "p1", "expected_answer": "a1", "evaluation_method": "exact_match"},
         ProviderResponse(provider="gemini", model_id="m1", text="a1", latency_ms=100.0, success=True, is_mock=False)),
        ({"question_id": "Q2", "category": "GK", "prompt": "p2", "expected_answer": "a2", "evaluation_method": "exact_match"},
         ProviderResponse(provider="gemini", model_id="m1", text="", latency_ms=50.0, success=False, is_mock=False, error_message="timeout")),
        ({"question_id": "Q3", "category": "SUM", "prompt": "p3", "expected_answer": "ref", "evaluation_method": "manual_review"},
         ProviderResponse(provider="gemini", model_id="m1", text="summary", latency_ms=200.0, success=True, is_mock=False)),
    ]
    for q, r in items:
        sc = score_response(q["expected_answer"], r.text, q["evaluation_method"], request_success=r.success)
        repo.save_response_and_score(run_id=run_id, model_db_id=None, question=q, response=r, score=sc)
    repo.finalize_run(run_id=run_id, status="completed", completed_requests=2, failed_requests=1, avg_score=1.0, avg_latency_ms=150.0)

    metrics = repo.get_dashboard_metrics(include_mock=False)
    assert metrics["avg_score"] == 1.0  # Failed Q2 (0.0) must NOT drag avg_score down to 0.5
    assert metrics["failed_requests"] == 1
    assert metrics["successful_requests"] == 2

    lb = repo.get_leaderboard(include_mock=False)
    assert lb[0]["avg_score"] == 1.0
    assert lb[0]["failed_requests"] == 1


def test_transaction_rollback_and_fk_enforcement(tmp_path: Path) -> None:
    repo = EvalRepository(tmp_path / "tx.db")
    # Inserting duplicate dataset name triggers UNIQUE rollback cleanly
    repo.create_dataset(name="UniqueSet", description="d", source_type="custom", questions=[])
    with pytest.raises(sqlite3.IntegrityError):
        repo.create_dataset(name="UniqueSet", description="dup", source_type="custom", questions=[])
    assert len(repo.list_datasets()) == 1

    # Inserting orphan response with non-existent run_id triggers FK error
    q = {"question_id": "Q1", "category": "GK", "prompt": "p", "expected_answer": "a", "evaluation_method": "exact_match"}
    r = ProviderResponse(provider="mock", model_id="m", text="a", success=True, is_mock=True)
    sc = score_response("a", "a", "exact_match")
    with pytest.raises(sqlite3.IntegrityError):
        repo.save_response_and_score(run_id=99999, model_db_id=None, question=q, response=r, score=sc)
