"""Task-appropriate scoring metrics for AI Evaluation Pipeline.

Supports:
- exact_match (deterministic)
- numeric with tolerance (deterministic)
- keyword matching with precision/recall/F1 (heuristic)
- text similarity using RapidFuzz + lightweight TF-IDF cosine (heuristic)
- manual_review placeholder for open-ended answers
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass, field
from typing import Any

from config import DEFAULT_SCORING_WEIGHTS
from evaluation.explanations import resolve_evaluation_method
from evaluation.reference_validator import validate_reference_answer
from evaluation.version import EVALUATOR_VERSION, HEURISTIC_DISCLAIMER

_PUNCT_RE = re.compile(r"[^\w\s]", flags=re.UNICODE)
_SPACE_RE = re.compile(r"\s+")
_NUM_RE = re.compile(r"[-+]?(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?")
_NEGATION_RE = re.compile(
    r"\b(?:not|never|cannot|can't|won't|don't|doesn't|didn't|isn't|aren't|wasn't|weren't|no longer|false|incorrect|wrong)\b",
    flags=re.IGNORECASE,
)


@dataclass
class ScoreResult:
    """Normalized scoring output for a single response."""

    evaluation_method: str
    is_heuristic: bool
    exact_match_score: float | None = None
    numeric_score: float | None = None
    keyword_score: float | None = None
    similarity_score: float | None = None
    precision_score: float | None = None
    recall_score: float | None = None
    f1_score: float | None = None
    auto_score: float | None = None
    manual_score: float | None = None
    final_score: float | None = None
    evaluator_version: str = EVALUATOR_VERSION
    details: dict[str, Any] = field(default_factory=dict)


def normalize_text(text: str) -> str:
    """Lowercase, collapse whitespace, and strip outer formatting punctuation.

    Preserves underscores so identifiers like `ai_evaluation_pipeline` stay intact.
    """
    if not text:
        return ""
    cleaned = text.strip().lower()
    cleaned = cleaned.strip("\"'`.,;:!?*")
    cleaned = _SPACE_RE.sub(" ", cleaned)
    return cleaned.strip()


def tokenize(text: str) -> list[str]:
    """Simple alphanumeric word tokenizer for lexical Precision/Recall/F1."""
    cleaned = _PUNCT_RE.sub(" ", (text or "").lower())
    return [tok for tok in cleaned.split() if tok]


def token_prf1(expected: str, actual: str) -> tuple[float, float, float]:
    """Compute token-level Precision, Recall, and F1 (0.0 to 1.0)."""
    exp_tokens = tokenize(expected)
    act_tokens = tokenize(actual)
    if not exp_tokens and not act_tokens:
        return 1.0, 1.0, 1.0
    if not exp_tokens or not act_tokens:
        return 0.0, 0.0, 0.0

    from collections import Counter

    exp_counts = Counter(exp_tokens)
    act_counts = Counter(act_tokens)
    overlap = sum((exp_counts & act_counts).values())
    if overlap == 0:
        return 0.0, 0.0, 0.0

    precision = overlap / len(act_tokens)
    recall = overlap / len(exp_tokens)
    f1 = (2 * precision * recall) / (precision + recall)
    return round(precision, 4), round(recall, 4), round(f1, 4)


def exact_match_score(expected: str, actual: str) -> float:
    """Return 1.0 if normalized non-empty strings match exactly, else 0.0."""
    norm_exp = normalize_text(expected)
    norm_act = normalize_text(actual)
    if not norm_exp or not norm_act:
        return 0.0
    return 1.0 if norm_exp == norm_act else 0.0


def extract_numbers(text: str) -> list[float]:
    """Extract numeric values from a response string."""
    numbers: list[float] = []
    for raw in _NUM_RE.findall(text or ""):
        try:
            numbers.append(float(raw.replace(",", "")))
        except ValueError:
            continue
    return numbers


def numeric_comparison_score(
    expected: str,
    actual: str,
    abs_tol: float = 1e-4,
    rel_tol: float = 1e-3,
) -> tuple[float, dict[str, Any]]:
    """Compare extracted numeric answers using configurable tolerance.

    Checks the last extracted number first (common for 'steps ... final answer: 42'),
    then falls back to any number in the response matching within tolerance.
    """
    exp_nums = extract_numbers(expected)
    act_nums = extract_numbers(actual)
    if not exp_nums:
        return 0.0, {"error": "No numeric value found in expected answer."}
    if not act_nums:
        return 0.0, {"expected_number": exp_nums[0], "extracted_numbers": [], "matched": False}

    target = exp_nums[0]
    last_num = act_nums[-1]
    if math.isclose(last_num, target, abs_tol=abs_tol, rel_tol=rel_tol):
        return 1.0, {
            "expected_number": target,
            "matched_number": last_num,
            "extracted_numbers": act_nums[:10],
            "abs_tol": abs_tol,
            "rel_tol": rel_tol,
            "matched": True,
            "ambiguous_multiple_numbers": len(act_nums) > 1,
        }

    # If multiple numbers appear and the final number disagrees with the expected answer,
    # do NOT award full credit to an earlier intermediate number unless it is uniquely matched.
    for candidate in reversed(act_nums[:-1]):
        if math.isclose(candidate, target, abs_tol=abs_tol, rel_tol=rel_tol):
            return 0.5, {
                "expected_number": target,
                "matched_number": candidate,
                "final_number": last_num,
                "extracted_numbers": act_nums[:10],
                "abs_tol": abs_tol,
                "rel_tol": rel_tol,
                "matched": False,
                "ambiguous_multiple_numbers": True,
                "note": "Expected value appeared earlier in response, but final number differed.",
            }

    return 0.0, {
        "expected_number": target,
        "extracted_numbers": act_nums[:10],
        "closest_number": min(act_nums, key=lambda n: abs(n - target)),
        "abs_tol": abs_tol,
        "rel_tol": rel_tol,
        "matched": False,
    }


def split_keywords(expected: str) -> list[str]:
    """Split expected answer into normalized keyword/phrase items."""
    parts = re.split(r"[,;\n]+", expected or "")
    keywords = [p.strip() for p in parts if p.strip()]
    return keywords


def _keyword_present(keyword: str, haystack: str) -> bool:
    """Match alphanumeric keywords on word boundaries to avoid hits like 'ok' in 'broken'."""
    needle = keyword.strip().lower()
    if not needle:
        return False
    # Use word-boundary matching when keyword starts/ends with alphanumeric characters
    left = r"\b" if needle[0].isalnum() else ""
    right = r"\b" if needle[-1].isalnum() else ""
    pattern = f"{left}{re.escape(needle)}{right}"
    return re.search(pattern, haystack) is not None


def _has_unexpected_negation(expected: str, actual: str) -> bool:
    """Flag potential negation/contradiction that lexical overlap cannot judge."""
    exp_neg = len(_NEGATION_RE.findall(expected or ""))
    act_neg = len(_NEGATION_RE.findall(actual or ""))
    return act_neg > exp_neg


def keyword_match_score(expected: str, actual: str) -> tuple[float, float, float, float, dict[str, Any]]:
    """Compute word-boundary keyword coverage plus Precision/Recall/F1 against expected phrases."""
    keywords = split_keywords(expected)
    if not keywords:
        return 0.0, 0.0, 0.0, 0.0, {"matched_keywords": [], "missing_keywords": []}

    if not (actual or "").strip():
        return (
            0.0,
            0.0,
            0.0,
            0.0,
            {
                "matched_keywords": [],
                "missing_keywords": keywords,
                "total_keywords": len(keywords),
                "negation_warning": False,
                "note": HEURISTIC_DISCLAIMER,
            },
        )

    haystack = actual.lower()
    matched: list[str] = []
    missing: list[str] = []

    for kw in keywords:
        if _keyword_present(kw, haystack):
            matched.append(kw)
        else:
            missing.append(kw)

    coverage = len(matched) / len(keywords)
    precision, recall, f1 = token_prf1(" ".join(keywords), actual)
    return (
        round(coverage, 4),
        precision,
        recall,
        f1,
        {
            "matched_keywords": matched,
            "missing_keywords": missing,
            "total_keywords": len(keywords),
            "negation_warning": _has_unexpected_negation(expected, actual),
            "note": HEURISTIC_DISCLAIMER,
        },
    )


def tfidf_cosine(expected: str, actual: str) -> float:
    """Compute lightweight TF-IDF cosine similarity between two strings (0.0 to 1.0)."""
    if not (expected or "").strip() or not (actual or "").strip():
        return 0.0
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.metrics.pairwise import cosine_similarity

    try:
        vectorizer = TfidfVectorizer(lowercase=True, ngram_range=(1, 2))
        matrix = vectorizer.fit_transform([expected, actual])
        sim = float(cosine_similarity(matrix[0:1], matrix[1:2])[0][0])
        return round(max(0.0, min(1.0, sim)), 4)
    except ValueError:
        # e.g., empty vocabulary after tokenization
        return 0.0


def text_similarity_score(expected: str, actual: str) -> tuple[float, float, float, float, dict[str, Any]]:
    """Blend RapidFuzz token-set similarity and TF-IDF cosine similarity."""
    if not (expected or "").strip() or not (actual or "").strip():
        return 0.0, 0.0, 0.0, 0.0, {"rapidfuzz_ratio": 0.0, "tfidf_cosine": 0.0}

    from rapidfuzz import fuzz

    rf_token_set = fuzz.token_set_ratio(expected, actual) / 100.0
    rf_ratio = fuzz.ratio(expected.lower(), actual.lower()) / 100.0
    rf_blend = 0.7 * rf_token_set + 0.3 * rf_ratio
    tf_sim = tfidf_cosine(expected, actual)
    blended = round(0.6 * rf_blend + 0.4 * tf_sim, 4)

    precision, recall, f1 = token_prf1(expected, actual)
    return (
        blended,
        precision,
        recall,
        f1,
        {
            "rapidfuzz_token_set": round(rf_token_set, 4),
            "rapidfuzz_ratio": round(rf_ratio, 4),
            "tfidf_cosine": tf_sim,
            "negation_warning": _has_unexpected_negation(expected, actual),
            "note": HEURISTIC_DISCLAIMER,
        },
    )


def parse_accepted_answers(expected_answer: str, accepted_answers: list[str] | str | None = None) -> list[str]:
    """Build list of accepted answers including primary expected answer."""
    candidates: list[str] = []
    if expected_answer and expected_answer.strip():
        candidates.append(expected_answer.strip())
    if isinstance(accepted_answers, str):
        for part in re.split(r"[|\n;]+", accepted_answers):
            if part.strip():
                candidates.append(part.strip())
    elif isinstance(accepted_answers, list):
        for part in accepted_answers:
            if str(part or "").strip():
                candidates.append(str(part).strip())
    seen: set[str] = set()
    unique: list[str] = []
    for c in candidates:
        k = c.lower()
        if k not in seen:
            seen.add(k)
            unique.append(c)
    return unique


def score_response(
    expected_answer: str,
    response_text: str,
    evaluation_method: str,
    *,
    question: str = "",
    accepted_answers: list[str] | str | None = None,
    keywords_override: list[str] | str | None = None,
    weights: dict[str, float] | None = None,
    numeric_abs_tol: float = 1e-4,
    numeric_rel_tol: float = 1e-3,
    request_success: bool = True,
) -> ScoreResult:
    """Dispatch scoring using Auto resolution, reference validation, and honest heuristics."""
    effective_method, resolution_reason = resolve_evaluation_method(
        evaluation_method, question, expected_answer
    )
    active_weights = {**DEFAULT_SCORING_WEIGHTS, **(weights or {})}

    if not request_success:
        return ScoreResult(
            evaluation_method=effective_method,
            is_heuristic=effective_method in {"keyword", "similarity"},
            auto_score=0.0,
            final_score=0.0,
            details={
                "reason": "Request failed before scoring; excluded from model correctness.",
                "requested_method": evaluation_method,
                "method_resolution": resolution_reason,
            },
        )

    # Safe deterministic arithmetic reference validation (no eval/exec)
    ref_check = validate_reference_answer(
        question,
        expected_answer,
        abs_tol=numeric_abs_tol,
        rel_tol=numeric_rel_tol,
    )
    ref_meta: dict[str, Any] = {
        "reference_verification_type": ref_check.verification_type,
        "reference_verified": ref_check.is_verified and not ref_check.has_mismatch,
        "reference_mismatch": ref_check.has_mismatch,
        "reference_expression": ref_check.expression,
        "reference_calculated": ref_check.calculated_value,
        "reference_expected": ref_check.expected_value,
        "reference_message": ref_check.message,
        "requested_method": evaluation_method,
        "method_resolution": resolution_reason,
    }

    if ref_check.has_mismatch:
        return ScoreResult(
            evaluation_method=effective_method,
            is_heuristic=False,
            auto_score=None,
            final_score=None,
            details=ref_meta,
        )

    if effective_method == "manual_review":
        return ScoreResult(
            evaluation_method="manual_review",
            is_heuristic=False,
            auto_score=None,
            final_score=None,
            details={
                **ref_meta,
                "status": "awaiting_manual_review",
                "note": "Open-ended response requires human review score (0% to 100%).",
            },
        )

    if not (response_text or "").strip():
        return ScoreResult(
            evaluation_method=effective_method,
            is_heuristic=effective_method in {"keyword", "similarity"},
            exact_match_score=0.0 if effective_method == "exact_match" else None,
            numeric_score=0.0 if effective_method == "numeric" else None,
            keyword_score=0.0 if effective_method == "keyword" else None,
            similarity_score=0.0 if effective_method in {"exact_match", "keyword", "similarity"} else None,
            auto_score=0.0,
            final_score=0.0,
            details={**ref_meta, "empty_response": True, "reason": "Model returned an empty response."},
        )

    if effective_method == "exact_match":
        accepted_list = parse_accepted_answers(expected_answer, accepted_answers)
        em = 1.0 if any(exact_match_score(cand, response_text) == 1.0 for cand in accepted_list) else 0.0
        sim, p, r, f1, sim_det = text_similarity_score(expected_answer, response_text)
        return ScoreResult(
            evaluation_method="exact_match",
            is_heuristic=False,
            exact_match_score=em,
            similarity_score=sim,
            precision_score=p,
            recall_score=r,
            f1_score=f1,
            auto_score=em,
            final_score=em,
            details={
                **ref_meta,
                "normalized_expected": normalize_text(expected_answer),
                "normalized_actual": normalize_text(response_text),
                "accepted_answers": accepted_list,
                "negation_warning": sim_det.get("negation_warning", False) if em == 0.0 else False,
            },
        )

    if effective_method == "numeric":
        accepted_list = parse_accepted_answers(expected_answer, accepted_answers)
        best_score = 0.0
        best_details: dict[str, Any] = {}
        for cand in accepted_list:
            cand_score, cand_det = numeric_comparison_score(
                cand,
                response_text,
                abs_tol=numeric_abs_tol,
                rel_tol=numeric_rel_tol,
            )
            if cand_score > best_score or not best_details:
                best_score = cand_score
                best_details = cand_det
            if best_score == 1.0:
                break
        return ScoreResult(
            evaluation_method="numeric",
            is_heuristic=False,
            numeric_score=best_score,
            auto_score=best_score,
            final_score=best_score,
            details={**ref_meta, **best_details, "accepted_answers": accepted_list},
        )

    if effective_method == "keyword":
        kw_source = (
            ", ".join(keywords_override)
            if isinstance(keywords_override, list)
            else (keywords_override or expected_answer)
        )
        kw_cov, p, r, f1, kw_details = keyword_match_score(str(kw_source), response_text)
        sim, _, _, _, sim_details = text_similarity_score(expected_answer, response_text)

        w_kw = max(0.0, float(active_weights.get("keyword", 0.5)))
        w_sim = max(0.0, float(active_weights.get("similarity", 0.3)))
        w_f1 = max(0.0, float(active_weights.get("f1", 0.2)))
        total_w = w_kw + w_sim + w_f1
        composite = (w_kw * kw_cov + w_sim * sim + w_f1 * f1) / total_w if total_w > 0 else kw_cov
        if kw_details.get("negation_warning"):
            composite = min(composite, 0.50)
        composite = round(max(0.0, min(1.0, composite)), 4)

        return ScoreResult(
            evaluation_method="keyword",
            is_heuristic=True,
            keyword_score=kw_cov,
            similarity_score=sim,
            precision_score=p,
            recall_score=r,
            f1_score=f1,
            auto_score=composite,
            final_score=composite,
            details={
                **ref_meta,
                **kw_details,
                "rapidfuzz_token_set": sim_details["rapidfuzz_token_set"],
                "tfidf_cosine": sim_details["tfidf_cosine"],
                "weights_used": {"keyword": w_kw, "similarity": w_sim, "f1": w_f1},
            },
        )

    sim, p, r, f1, sim_details = text_similarity_score(expected_answer, response_text)
    w_sim = max(0.0, float(active_weights.get("similarity", 0.6)))
    w_f1 = max(0.0, float(active_weights.get("f1", 0.4)))
    total_w = w_sim + w_f1
    composite = (w_sim * sim + w_f1 * f1) / total_w if total_w > 0 else sim
    if sim_details.get("negation_warning"):
        composite = min(composite, 0.50)
    composite = round(max(0.0, min(1.0, composite)), 4)

    return ScoreResult(
        evaluation_method="similarity",
        is_heuristic=True,
        similarity_score=sim,
        precision_score=p,
        recall_score=r,
        f1_score=f1,
        auto_score=composite,
        final_score=composite,
        details={
            **ref_meta,
            **sim_details,
            "weights_used": {"similarity": w_sim, "f1": w_f1},
        },
    )
