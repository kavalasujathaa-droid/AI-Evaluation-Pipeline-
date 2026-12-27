"""Mandatory 14+ regression tests for critical bug fixes, reference validation, and rescoring."""

from __future__ import annotations

from pathlib import Path

from database.repository import EvalRepository
from datasets.manager import parse_csv_bytes, validate_records
from evaluation.explanations import classify_status, explain_result, resolve_evaluation_method
from evaluation.reference_validator import safe_calculate_arithmetic, validate_reference_answer
from evaluation.scorers import score_response
from providers.base import ProviderResponse


def test_reg_01_25_plus_25_expected_50_actual_50() -> None:
    sc = score_response("50", "50", "auto", question="25 + 25")
    assert sc.evaluation_method == "numeric"
    assert sc.final_score == 1.0
    assert classify_status(method=sc.evaluation_method, final_score=sc.final_score, success=True, details=sc.details) == "Passed"


def test_reg_02_25_plus_25_expected_50_actual_51() -> None:
    sc = score_response("50", "51", "auto", question="25 + 25")
    assert sc.evaluation_method == "numeric"
    assert sc.final_score == 0.0
    assert classify_status(method=sc.evaluation_method, final_score=sc.final_score, success=True, details=sc.details) == "Failed"


def test_reg_03_25_plus_45_expected_50_actual_70_flags_invalid_reference() -> None:
    sc = score_response("50", "70", "auto", question="25 + 45")
    assert sc.details["reference_mismatch"] is True
    assert sc.details["reference_calculated"] == 70.0
    assert sc.final_score is None  # Excluded from model correctness!
    st = classify_status(method=sc.evaluation_method, final_score=sc.final_score, success=True, details=sc.details)
    assert st == "Reference mismatch"
    expl = explain_result(
        method=sc.evaluation_method,
        expected_answer="50",
        response_text="70",
        final_score=sc.final_score,
        success=True,
        details=sc.details,
    )
    assert "70" in expl and "50" in expl and "excluded" in expl.lower()


def test_reg_04_25_plus_45_expected_70_actual_70() -> None:
    sc = score_response("70", "70", "auto", question="25 + 45")
    assert sc.details["reference_verified"] is True
    assert sc.final_score == 1.0
    assert classify_status(method=sc.evaluation_method, final_score=sc.final_score, success=True, details=sc.details) == "Passed"


def test_reg_05_tokyo_case_insensitive_exact_match() -> None:
    sc = score_response("Tokyo", "tokyo", "auto", question="Capital of Japan?")
    assert sc.evaluation_method == "exact_match"
    assert sc.final_score == 1.0
    assert classify_status(method=sc.evaluation_method, final_score=sc.final_score, success=True, details=sc.details) == "Passed"


def test_reg_06_tokyo_vs_london_fails() -> None:
    sc = score_response("Tokyo", "London", "auto", question="Capital of Japan?")
    assert sc.evaluation_method == "exact_match"
    assert sc.final_score == 0.0
    assert classify_status(method=sc.evaluation_method, final_score=sc.final_score, success=True, details=sc.details) == "Failed"


def test_reg_07_numeric_50_vs_50_point_0() -> None:
    sc = score_response("50", "50.0", "numeric")
    assert sc.final_score == 1.0
    assert classify_status(method=sc.evaluation_method, final_score=sc.final_score, success=True, details=sc.details) == "Passed"


def test_reg_08_numeric_embedded_in_sentence() -> None:
    sc = score_response("50", "The answer is 50.", "numeric")
    assert sc.final_score == 1.0
    assert classify_status(method=sc.evaluation_method, final_score=sc.final_score, success=True, details=sc.details) == "Passed"


def test_reg_09_numeric_conflicting_final_number_never_full_credit() -> None:
    sc = score_response("50", "Initially 50, but the final answer is 80.", "numeric")
    assert sc.final_score is not None and sc.final_score < 1.0
    assert sc.details["ambiguous_multiple_numbers"] is True
    assert classify_status(method=sc.evaluation_method, final_score=sc.final_score, success=True, details=sc.details) != "Passed"


def test_reg_10_contradictory_factual_response_no_full_correctness() -> None:
    sc = score_response("Tokyo", "The capital of Japan is not Tokyo.", "exact_match")
    assert sc.final_score == 0.0
    assert classify_status(method=sc.evaluation_method, final_score=sc.final_score, success=True, details=sc.details) != "Passed"

    sc_kw = score_response("evaporation, condensation", "Water cycle does NOT include evaporation or condensation.", "keyword")
    assert sc_kw.details["negation_warning"] is True
    assert sc_kw.final_score is not None and sc_kw.final_score <= 0.50
    assert classify_status(method=sc_kw.evaluation_method, final_score=sc_kw.final_score, success=True, details=sc_kw.details) != "Passed"


def test_reg_11_empty_response() -> None:
    sc = score_response("Tokyo", "   ", "exact_match")
    assert sc.final_score == 0.0
    assert sc.details.get("empty_response") is True
    expl = explain_result(method=sc.evaluation_method, expected_answer="Tokyo", response_text="", final_score=0.0, success=True, details=sc.details)
    assert "empty" in expl.lower()


def test_reg_12_api_timeout_is_request_failure_not_incorrect() -> None:
    sc = score_response("50", "", "numeric", request_success=False)
    st = classify_status(method=sc.evaluation_method, final_score=sc.final_score, success=False, details=sc.details)
    assert st == "Request failed"
    expl = explain_result(method="numeric", expected_answer="50", response_text="", final_score=0.0, success=False, error_type="timeout")
    assert "not an incorrect model answer" in expl.lower()


def test_reg_13_manual_review_pending_then_scored(tmp_path: Path) -> None:
    repo = EvalRepository(tmp_path / "mr.db")
    rid = repo.create_run(run_name="MR", dataset_id=None, dataset_name="S", is_mock=True, evaluator_version="1.2.0", settings={}, weights={}, total_questions=1)
    q = {"question_id": "MR-1", "category": "Open", "prompt": "Write a poem.", "expected_answer": "", "evaluation_method": "auto"}
    r = ProviderResponse(provider="mock", model_id="m", text="Roses are red...", latency_ms=100.0, success=True, is_mock=True)
    sc = score_response("", r.text, "auto", question=q["prompt"])
    assert sc.evaluation_method == "manual_review"
    assert sc.final_score is None
    resp_id = repo.save_response_and_score(run_id=rid, model_db_id=None, question=q, response=r, score=sc)
    repo.finalize_run(run_id=rid, status="completed", completed_requests=1, failed_requests=0, avg_score=None, avg_latency_ms=100.0)
    assert classify_status(method="manual_review", final_score=None, success=True) == "Needs manual review"

    repo.update_manual_review(resp_id, 0.85, "Good imagery")
    row = repo.get_run_results([rid])[0]
    assert row["manual_score"] == 0.85
    assert row["final_score"] == 0.85


def test_reg_14_auto_method_updates_without_stale_state() -> None:
    m1, _ = resolve_evaluation_method("auto", "What is 25 + 25?", "")
    assert m1 == "manual_review"
    m2, _ = resolve_evaluation_method("auto", "What is 25 + 25?", "50")
    assert m2 == "numeric"
    m3, _ = resolve_evaluation_method("auto", "Capital of Japan?", "Tokyo")
    assert m3 == "exact_match"
    # Explicit user override is never silently changed
    m4, _ = resolve_evaluation_method("keyword", "What is 25 + 25?", "50")
    assert m4 == "keyword"


def test_safe_arithmetic_parser_blocks_code_injection() -> None:
    assert safe_calculate_arithmetic("__import__('os').system('echo hi')") is None
    assert safe_calculate_arithmetic("2 ** 999999") is None
    assert safe_calculate_arithmetic("10 / 0") is None
    assert safe_calculate_arithmetic("(12 + 8) * 3 / 2") == 30.0
    assert validate_reference_answer("What is 25 + 45?", "50").has_mismatch is True
    assert validate_reference_answer("What is 2026-12-27?", "2026").has_mismatch is False


def test_rescore_response_zero_api_calls_and_revision_tracking(tmp_path: Path) -> None:
    repo = EvalRepository(tmp_path / "rescore.db")
    rid = repo.create_run(run_name="RS", dataset_id=None, dataset_name="S", is_mock=False, evaluator_version="1.2.0", settings={}, weights={}, total_questions=1)
    q = {"question_id": "MATH-X", "category": "Math", "prompt": "25 + 45", "expected_answer": "50", "evaluation_method": "auto"}
    r = ProviderResponse(provider="gemini", model_id="gemini-3.5-flash-lite", text="70", latency_ms=1100.0, success=True, is_mock=False)
    sc = score_response("50", "70", "auto", question="25 + 45")
    assert sc.final_score is None
    resp_id = repo.save_response_and_score(run_id=rid, model_db_id=None, question=q, response=r, score=sc)
    repo.finalize_run(run_id=rid, status="completed", completed_requests=1, failed_requests=0, avg_score=None, avg_latency_ms=1100.0)

    # Fix expected reference to 70 and re-score WITHOUT calling Gemini!
    new_sc = repo.rescore_response(resp_id, expected_answer="70", evaluation_method="auto")
    assert new_sc.final_score == 1.0
    assert new_sc.details["revision"] == 2
    saved = repo.get_run_results([rid])[0]
    assert saved["response_text"] == "70"  # Original AI output preserved
    assert saved["final_score"] == 1.0
    assert repo.list_runs()[0]["avg_score"] == 1.0


def test_accepted_alternative_answers() -> None:
    sc = score_response("NYC", "New York City", "exact_match", accepted_answers="New York City|New York")
    assert sc.final_score == 1.0


def test_minimal_csv_upload_question_and_expected_answer() -> None:
    raw = b"question,expected_answer\n25 + 45,70\nCapital of Japan?,Tokyo\n"
    res = parse_csv_bytes(raw)
    assert res.valid is True
    assert len(res.records) == 2
    assert res.records[0]["question_id"] == "Q-001"
    assert res.records[0]["evaluation_method"] == "auto"
