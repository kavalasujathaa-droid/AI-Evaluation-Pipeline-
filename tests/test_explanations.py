"""Unit tests for deterministic evaluation statuses, explanations, and method recommendations."""

from __future__ import annotations

from evaluation.explanations import (
    classify_status,
    evaluation_method_kind,
    explain_result,
    recommend_evaluation_method,
    scoring_formula_description,
)


def test_recommend_evaluation_method() -> None:
    assert recommend_evaluation_method("252")[0] == "numeric"
    assert recommend_evaluation_method("Tokyo")[0] == "exact_match"
    assert recommend_evaluation_method("red, green, blue")[0] == "keyword"
    assert recommend_evaluation_method("")[0] == "manual_review"
    long_prose = " ".join(["word"] * 18)
    assert recommend_evaluation_method(long_prose)[0] == "manual_review"


def test_classify_status_all_six_outcomes() -> None:
    assert classify_status(method="exact_match", final_score=1.0, success=True) == "Passed"
    assert classify_status(method="numeric", final_score=0.5, success=True) == "Partial match"
    assert classify_status(method="exact_match", final_score=0.0, success=True) == "Failed"
    assert classify_status(method="manual_review", final_score=None, success=True) == "Needs manual review"
    assert classify_status(method="manual_review", final_score=0.9, success=True, manual_score=0.9) == "Passed"
    assert classify_status(method="exact_match", final_score=0.0, success=False) == "Request failed"
    assert classify_status(method="exact_match", final_score=None, success=True, cancelled=True) == "Cancelled"
    # High heuristic score with unexpected negation must NOT silently pass
    assert (
        classify_status(
            method="keyword",
            final_score=0.9,
            success=True,
            details={"negation_warning": True},
        )
        == "Partial match"
    )


def test_explain_result_plain_english_and_honesty() -> None:
    ex_ok = explain_result(
        method="exact_match",
        expected_answer="Tokyo",
        response_text="Tokyo",
        final_score=1.0,
        success=True,
    )
    assert "exactly matches" in ex_ok.lower()

    ex_num = explain_result(
        method="numeric",
        expected_answer="252",
        response_text="245",
        final_score=0.0,
        success=True,
        details={"expected_number": 252, "closest_number": 245},
    )
    assert "252" in ex_num and "245" in ex_num

    ex_kw = explain_result(
        method="keyword",
        expected_answer="a, b, c, d, e, f",
        response_text="a b c d",
        final_score=0.67,
        success=True,
        details={"matched_keywords": ["a", "b", "c", "d"], "missing_keywords": ["e", "f"], "total_keywords": 6},
    )
    assert "4 of 6" in ex_kw
    assert "does not prove factual correctness" in ex_kw.lower()

    ex_sim = explain_result(
        method="similarity",
        expected_answer="ref",
        response_text="paraphrase",
        final_score=0.36,
        success=True,
        similarity_score=0.39,
    )
    assert "different wording" in ex_sim.lower()
    assert "does not establish factual correctness" in ex_sim.lower()

    ex_to = explain_result(
        method="exact_match",
        expected_answer="Tokyo",
        response_text="",
        final_score=0.0,
        success=False,
        error_type="timeout",
    )
    assert "timed out" in ex_to.lower()
    assert "not an incorrect model answer" in ex_to.lower()


def test_method_kind_and_formula_descriptions() -> None:
    assert "Deterministic" in evaluation_method_kind("exact_match")
    assert "Heuristic" in evaluation_method_kind("similarity")
    assert "Human" in evaluation_method_kind("manual_review")
    assert "keyword_coverage" in scoring_formula_description("keyword", {"keyword": 0.5, "similarity": 0.3, "f1": 0.2})
