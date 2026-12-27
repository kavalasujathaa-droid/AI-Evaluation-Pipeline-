"""Deterministic evaluation status classification, Auto method resolution, and plain-English explanations.

Zero external API calls. Every explanation is grounded strictly in actual
evaluator outputs, score breakdowns, reference checks, and error metadata.
"""

from __future__ import annotations

import json
import re
from typing import Any

from evaluation.reference_validator import extract_arithmetic_expression, format_number

HEURISTIC_PASS_THRESHOLD = 0.80
HEURISTIC_PARTIAL_THRESHOLD = 0.40

_NUM_ONLY_RE = re.compile(r"^\s*[-+]?(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?%?\s*$")
_SUBJECTIVE_HINTS = (
    "explain why",
    "write a ",
    "draft a ",
    "summarize",
    "compare ",
    "opinion",
    "pros and cons",
    "executive summary",
    "story",
    "essay",
)

STATUS_META: dict[str, tuple[str, str]] = {
    "Passed": ("Passed", "ok"),
    "Partial match": ("Partial match", "warn"),
    "Failed": ("Failed", "err"),
    "Reference mismatch": ("Reference mismatch", "warn"),
    "Needs manual review": ("Needs manual review", "warn"),
    "Request failed": ("Request failed", "err"),
    "Cancelled": ("Cancelled", "neutral"),
}


def recommend_evaluation_method(expected_answer: str, question: str = "") -> tuple[str, str]:
    """Recommend the most appropriate concrete evaluation method from question and expected answer."""
    exp = (expected_answer or "").strip()
    q_low = (question or "").strip().lower()

    if not exp:
        return "manual_review", "No expected answer provided, so manual review is recommended."

    # Strongest signal: numeric expected answer or unambiguous arithmetic expression in question
    if _NUM_ONLY_RE.match(exp):
        if extract_arithmetic_expression(question):
            return "numeric", "Detected an arithmetic question and numeric reference, so numeric comparison applies."
        return "numeric", "Expected answer is a single number, so numeric comparison applies."

    if any(hint in q_low for hint in ("summarize", "summary")) and "," not in exp and len(exp.split()) >= 6:
        return "similarity", "Summarization task with reference sentence, so text similarity applies (heuristic)."

    if "," in exp or ";" in exp:
        parts = [p.strip() for p in re.split(r"[,;]+", exp) if p.strip()]
        if len(parts) >= 2 and all(len(p.split()) <= 4 for p in parts):
            return "keyword", "Expected answer lists specific terms or phrases, so keyword evaluation applies."

    words = exp.split()
    if len(words) <= 4 and not any(h in q_low for h in _SUBJECTIVE_HINTS):
        return "exact_match", "Expected answer is a concise factual value or identifier, so exact match applies."

    if len(words) >= 14 or any(h in q_low for h in _SUBJECTIVE_HINTS):
        return "manual_review", "Open-ended or subjective task, so manual review is recommended."

    return "similarity", "Short descriptive expected answer, so text similarity applies (heuristic)."


def resolve_evaluation_method(
    requested_method: str,
    question: str,
    expected_answer: str,
) -> tuple[str, str]:
    """Resolve 'auto' to a concrete evaluation method; preserve explicit user overrides."""
    req = (requested_method or "auto").strip().lower()
    if req == "auto":
        return recommend_evaluation_method(expected_answer, question)
    return req, f"Explicitly selected by user ({req})."


def classify_status(
    *,
    method: str,
    final_score: float | None,
    success: bool,
    manual_score: float | None = None,
    cancelled: bool = False,
    details: dict[str, Any] | None = None,
) -> str:
    """Classify one response into a single transparent evaluation status."""
    if cancelled:
        return "Cancelled"
    if not success:
        return "Request failed"

    det = details or {}
    if det.get("reference_mismatch"):
        return "Reference mismatch"

    m = (method or "similarity").strip().lower()

    if m == "manual_review" and manual_score is None:
        return "Needs manual review"

    if final_score is None:
        return "Needs manual review"

    if det.get("negation_warning"):
        # Never assign Passed when a contradiction/negation warning was triggered
        return "Needs manual review" if m == "manual_review" else "Partial match"

    if m in {"exact_match", "numeric"}:
        if final_score >= 1.0 - 1e-9:
            return "Passed"
        if final_score >= 0.5 - 1e-9:
            return "Partial match"
        return "Failed"

    if final_score >= HEURISTIC_PASS_THRESHOLD:
        return "Passed"
    if final_score >= HEURISTIC_PARTIAL_THRESHOLD:
        return "Partial match"
    return "Failed"


def _parse_details(raw_details: Any) -> dict[str, Any]:
    if isinstance(raw_details, dict):
        return raw_details
    if isinstance(raw_details, str) and raw_details.strip():
        try:
            parsed = json.loads(raw_details)
            return parsed if isinstance(parsed, dict) else {}
        except (TypeError, ValueError):
            return {}
    return {}


def explain_result(
    *,
    method: str,
    expected_answer: str,
    response_text: str,
    final_score: float | None,
    success: bool,
    error_type: str | None = None,
    error_message: str | None = None,
    keyword_score: float | None = None,
    similarity_score: float | None = None,
    manual_score: float | None = None,
    details: Any = None,
) -> str:
    """Generate a factual, plain-English explanation strictly from evaluator outputs."""
    det = _parse_details(details)
    m = (method or "similarity").strip().lower()

    if not success:
        et = (error_type or "").lower()
        if et == "timeout":
            return "The request timed out before an answer was received. This is a request failure, not an incorrect model answer."
        if et in {"quota_exceeded", "rate_limited"}:
            return "The provider free-tier quota or rate limit was reached. Evaluation stopped to protect your quota."
        if et in {"missing_key", "auth_error"}:
            return "Authentication failed or the API key is missing. Add a valid free-tier Gemini key in Settings."
        if et == "network_error":
            return "The provider could not be reached over the network. This is a connection issue, not a model error."
        if et == "model_unavailable":
            return "The selected model is unavailable for this account. Choose another verified free-tier model."
        if error_message:
            return f"The request failed before scoring: {error_message[:180]}"
        return "The request failed before an answer was received. This is not counted as an incorrect model answer."

    if det.get("reference_mismatch"):
        expr = det.get("reference_expression") or "the expression"
        calc = det.get("reference_calculated")
        exp_val = det.get("reference_expected")
        calc_s = format_number(float(calc)) if calc is not None else "unknown"
        exp_s = format_number(float(exp_val)) if exp_val is not None else expected_answer
        return (
            f"The reference answer is inconsistent with the verified calculation: "
            f"{expr} equals {calc_s}, but the expected answer was entered as {exp_s}. "
            "This question is excluded from model correctness until the reference is fixed."
        )

    if m == "manual_review":
        if manual_score is not None:
            return f"Human reviewer assigned a score of {manual_score * 100:.0f}%."
        return "This open-ended answer needs human review before a final correctness score can be assigned."

    actual_clean = (response_text or "").strip()
    if not actual_clean:
        return "The model returned an empty answer, so it received 0%."

    if m == "exact_match":
        if final_score is not None and final_score >= 1.0 - 1e-9:
            return "The model's answer exactly matches the expected answer (or an accepted alternative) after case and punctuation normalization."
        if expected_answer.strip().lower() == actual_clean.lower():
            return "The model's answer matches the expected answer after case normalization."
        return (
            f"The expected answer was '{expected_answer.strip()}', "
            f"but the model returned '{actual_clean[:120]}'."
        )

    if m == "numeric":
        exp_num = det.get("expected_number")
        matched_num = det.get("matched_number")
        closest_num = det.get("closest_number")
        final_num = det.get("final_number")
        if final_score is not None and final_score >= 1.0 - 1e-9:
            if det.get("reference_verified"):
                return f"Both numerical answers are equal ({format_number(float(matched_num))}), and the reference calculation is verified."
            return f"Both numerical answers are equal ({format_number(float(matched_num))}) within tolerance."
        if det.get("ambiguous_multiple_numbers") and final_num is not None:
            return (
                f"Initially mentioned {format_number(float(exp_num))}, "
                f"but the final numerical answer was {format_number(float(final_num))}. "
                "Flagged as ambiguous and not awarded full credit."
            )
        if exp_num is not None and closest_num is not None:
            return (
                f"The expected answer was {format_number(float(exp_num))}, "
                f"but the model returned {format_number(float(closest_num))}."
            )
        return "No matching numerical value could be extracted from the model response."

    if m == "keyword":
        matched = det.get("matched_keywords") or []
        missing = det.get("missing_keywords") or []
        total = int(det.get("total_keywords") or (len(matched) + len(missing)))
        parts = []
        if total > 0:
            parts.append(f"The response matched {len(matched)} of {total} expected keywords.")
        elif keyword_score is not None:
            parts.append(f"Keyword coverage was {keyword_score * 100:.0f}%.")
        if missing:
            parts.append(f"Missing: {', '.join(str(x) for x in missing[:6])}.")
        if det.get("negation_warning"):
            parts.append("This response contains a possible contradiction and requires review.")
        else:
            parts.append("Keyword coverage is a heuristic and does not prove factual correctness.")
        return " ".join(parts)

    sim_val = similarity_score if similarity_score is not None else final_score
    parts = []
    if sim_val is not None:
        if sim_val < 0.7:
            parts.append(f"The answer used different wording from the reference answer ({sim_val * 100:.1f}% similarity).")
        else:
            parts.append(f"Text similarity to the reference wording is {sim_val * 100:.1f}%.")
    if det.get("negation_warning"):
        parts.append("This response contains a possible contradiction and requires review.")
    else:
        parts.append(
            "This similarity score does not establish factual correctness; valid paraphrases may score lower."
        )
    return " ".join(parts)


def evaluation_method_kind(method: str) -> str:
    """Return honest evaluation category label for a scoring method."""
    m = (method or "").strip().lower()
    if m in {"exact_match", "numeric"}:
        return "Deterministic correctness"
    if m == "keyword":
        return "Keyword coverage (heuristic)"
    if m == "manual_review":
        return "Human-reviewed correctness"
    return "Heuristic similarity"


def scoring_formula_description(method: str, weights: dict[str, Any] | None = None) -> str:
    """Return a concise description of the formula used for the method."""
    m = (method or "").strip().lower()
    w = weights or {}
    if m == "exact_match":
        return "1.0 if normalized(actual) matches expected or any accepted alternative; else 0.0."
    if m == "numeric":
        return "1.0 if final extracted number matches within tolerance; 0.5 if only an earlier number matches; else 0.0."
    if m == "keyword":
        wk = w.get("keyword", 0.5)
        ws = w.get("similarity", 0.3)
        wf = w.get("f1", 0.2)
        return f"({wk} * keyword_coverage + {ws} * similarity + {wf} * token_F1) / ({wk} + {ws} + {wf}). Capped at 0.50 if contradiction detected."
    if m == "manual_review":
        return "No automatic score. Final score is assigned by a human reviewer (0 to 100%)."
    ws = w.get("similarity", 0.6)
    wf = w.get("f1", 0.4)
    return f"({ws} * similarity + {wf} * token_F1) / ({ws} + {wf}). Capped at 0.50 if contradiction detected."
