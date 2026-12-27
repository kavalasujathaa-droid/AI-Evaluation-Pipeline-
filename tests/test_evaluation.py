"""Unit tests for all scoring methods and evaluation runner behaviors."""

from __future__ import annotations

from evaluation.scorers import (
    exact_match_score,
    keyword_match_score,
    numeric_comparison_score,
    score_response,
    text_similarity_score,
    token_prf1,
)


def test_exact_match_normalizes_case_and_punctuation() -> None:
    assert exact_match_score("Tokyo", "  tokyo. ") == 1.0
    assert exact_match_score("Tokyo", "Osaka") == 0.0


def test_numeric_comparison_with_tolerance() -> None:
    score, details = numeric_comparison_score("252", "The final answer is 252.")
    assert score == 1.0 and details["matched"] is True

    score_tol, _ = numeric_comparison_score("3.1416", "3.1415", abs_tol=1e-3)
    assert score_tol == 1.0

    score_miss, details_miss = numeric_comparison_score("60", "The answer is 75")
    assert score_miss == 0.0 and details_miss["matched"] is False


def test_keyword_matching_and_prf1() -> None:
    cov, p, r, f1, details = keyword_match_score(
        "evaporation, condensation, precipitation",
        "The cycle involves evaporation and condensation before precipitation falls.",
    )
    assert cov == 1.0
    assert 0.0 < p <= 1.0
    assert r == 1.0
    assert f1 > 0.0
    assert details["missing_keywords"] == []


def test_similarity_distinguishes_close_vs_unrelated() -> None:
    high, _, _, _, _ = text_similarity_score(
        "Solar panels generate clean electricity from sunlight.",
        "Solar panels produce clean electricity using sunlight.",
    )
    low, _, _, _, _ = text_similarity_score(
        "Solar panels generate clean electricity from sunlight.",
        "Bananas grow quickly in tropical forests.",
    )
    assert high > 0.6
    assert low < 0.35


def test_token_prf1_handles_empty() -> None:
    assert token_prf1("", "") == (1.0, 1.0, 1.0)
    assert token_prf1("hello", "") == (0.0, 0.0, 0.0)


def test_score_response_manual_review_and_failed_request() -> None:
    mr = score_response("ref", "Some essay", "manual_review")
    assert mr.auto_score is None
    assert mr.final_score is None
    assert mr.is_heuristic is False

    failed = score_response("Tokyo", "", "exact_match", request_success=False)
    assert failed.auto_score == 0.0
    assert failed.final_score == 0.0
    assert "failed" in failed.details["reason"].lower()


def test_score_response_heuristic_flag_and_custom_weights() -> None:
    res = score_response(
        "alpha, beta, gamma",
        "alpha only here",
        "keyword",
        weights={"keyword": 1.0, "similarity": 0.0, "f1": 0.0},
    )
    assert res.is_heuristic is True
    assert round(res.final_score or 0.0, 2) == 0.33


def test_exact_match_handles_markdown_empty_and_underscores() -> None:
    assert exact_match_score("Tokyo", "**Tokyo**.") == 1.0
    assert exact_match_score("ai_evaluation_pipeline", "`ai_evaluation_pipeline`") == 1.0
    assert exact_match_score("Tokyo", "") == 0.0
    assert exact_match_score("", "") == 0.0


def test_keyword_word_boundaries_prevent_substring_false_positives() -> None:
    cov, _, _, _, details = keyword_match_score(
        "status, ok, count, 3",
        "The status is broken and count is 30.",
    )
    # Only 'status' and 'count' match; 'ok' must NOT match 'broken' and '3' must NOT match '30'
    assert cov == 0.5
    assert "ok" in details["missing_keywords"]
    assert "3" in details["missing_keywords"]


def test_keyword_matches_code_symbols() -> None:
    cov, _, _, _, details = keyword_match_score(
        "def is_palindrome, lower, return, [::-1]",
        "def is_palindrome(s): cleaned = s.lower(); return cleaned == cleaned[::-1]",
    )
    assert cov == 1.0
    assert details["missing_keywords"] == []


def test_negation_and_contradiction_trigger_warning() -> None:
    _, _, _, _, kw_det = keyword_match_score(
        "evaporation, condensation, precipitation",
        "The water cycle does NOT include evaporation, condensation, or precipitation.",
    )
    assert kw_det["negation_warning"] is True

    _, _, _, _, sim_det = text_similarity_score(
        "Solar panels reduce greenhouse gas emissions.",
        "Solar panels do not reduce greenhouse gas emissions.",
    )
    assert sim_det["negation_warning"] is True


def test_numeric_edge_cases_commas_negatives_and_multiple_numbers() -> None:
    s_comma, _ = numeric_comparison_score("1000", "The total is $1,000.00.")
    assert s_comma == 1.0

    s_neg, _ = numeric_comparison_score("-7", "Solving gives x = -7")
    assert s_neg == 1.0

    # Contradictory final number should NOT get full 1.0 credit
    s_ambig, det_ambig = numeric_comparison_score("252", "I thought 252 first, so the final answer is 999.")
    assert s_ambig == 0.5
    assert det_ambig["ambiguous_multiple_numbers"] is True
    assert det_ambig["matched"] is False


def test_zero_weights_and_empty_inputs_stay_bounded() -> None:
    res_zero = score_response(
        "alpha, beta",
        "alpha beta",
        "keyword",
        weights={"keyword": 0.0, "similarity": 0.0, "f1": 0.0},
    )
    assert res_zero.final_score == 1.0

    res_empty = score_response("Solar energy saves money.", "   ", "similarity")
    assert res_empty.final_score == 0.0
    assert res_empty.similarity_score == 0.0
