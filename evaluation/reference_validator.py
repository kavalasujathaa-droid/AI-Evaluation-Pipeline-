"""Safe deterministic mathematical verification & reference validation.

Supports:
- Arithmetic expressions (+, -, *, /, unary +/-, parentheses, unicode × ÷ −)
- Percentage expressions (e.g., "20% of 150", "What is 15% of 240?", "50 is what percent of 200?")
- Fractions (e.g., "1/2 + 1/3", "3/4 * 8", "simplify 6/8") via `fractions.Fraction`
- Independent calculation even when the user does NOT provide an expected answer.

Uses Python's `ast` parser with a strict allowlist of operators.
NEVER executes user input via `eval()` or `exec()`.
"""

from __future__ import annotations

import ast
import math
import operator
import re
from dataclasses import dataclass
from fractions import Fraction
from typing import Any

MAX_EXPR_LENGTH = 120
MAX_AST_NODES = 40
MAX_ABS_VALUE = 1e12

_BINARY_OPS: dict[type[ast.operator], Any] = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
}

_UNARY_OPS: dict[type[ast.unaryop], Any] = {
    ast.UAdd: operator.pos,
    ast.USub: operator.neg,
}

_EXPR_CANDIDATE_RE = re.compile(
    r"(?<![A-Za-z0-9_])"
    r"((?:\(\s*)*[-+]?\d+(?:\.\d+)?(?:\s*\))*"
    r"(?:\s*[\+\-\*/×÷]\s*(?:\(\s*)*[-+]?\d+(?:\.\d+)?(?:\s*\))*)+)"
    r"(?![A-Za-z0-9_])"
)
_NUM_ONLY_RE = re.compile(r"^\s*[-+]?(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?\s*%?\s*$")
_FRACTION_ONLY_RE = re.compile(r"^\s*([-+]?\d+)\s*/\s*([-+]?\d+)\s*$")

# Percentage word patterns
_PCT_OF_RE = re.compile(
    r"([-+]?\d+(?:\.\d+)?)\s*%\s*of\s*([-+]?\d+(?:,\d{3})*(?:\.\d+)?)",
    flags=re.IGNORECASE,
)
_WHAT_PCT_OF_RE = re.compile(
    r"([-+]?\d+(?:,\d{3})*(?:\.\d+)?)\s+is\s+what\s+(?:%|percent|percentage)\s+of\s+([-+]?\d+(?:,\d{3})*(?:\.\d+)?)",
    flags=re.IGNORECASE,
)
_PCT_CHANGE_INC_RE = re.compile(
    r"increase\s+([-+]?\d+(?:,\d{3})*(?:\.\d+)?)\s+by\s+([-+]?\d+(?:\.\d+)?)\s*%",
    flags=re.IGNORECASE,
)
_PCT_CHANGE_DEC_RE = re.compile(
    r"decrease\s+([-+]?\d+(?:,\d{3})*(?:\.\d+)?)\s+by\s+([-+]?\d+(?:\.\d+)?)\s*%",
    flags=re.IGNORECASE,
)


@dataclass(frozen=True)
class MathVerificationResult:
    """Result of independently solving a supported deterministic math question."""

    solved: bool
    expression: str | None = None
    calculated_value: float | None = None
    formatted_value: str = ""
    exact_fraction: str | None = None
    kind: str = "none"  # "arithmetic" | "percentage" | "fraction" | "none"
    steps: str = ""


@dataclass(frozen=True)
class ReferenceCheckResult:
    """Result of checking an expected answer against deterministic math."""

    verification_type: str  # "arithmetic_verified" | "arithmetic_mismatch" | "unverified"
    is_verified: bool
    has_mismatch: bool
    expression: str | None = None
    calculated_value: float | None = None
    expected_value: float | None = None
    message: str = ""
    steps: str = ""


def _safe_eval_node(node: ast.AST, counter: list[int]) -> float:
    counter[0] += 1
    if counter[0] > MAX_AST_NODES:
        raise ValueError("Expression complexity limit exceeded.")

    if isinstance(node, ast.Expression):
        return _safe_eval_node(node.body, counter)

    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)) and not isinstance(node.value, bool):
        val = float(node.value)
        if not math.isfinite(val) or abs(val) > MAX_ABS_VALUE:
            raise ValueError("Number exceeds allowed magnitude.")
        return val

    if isinstance(node, ast.UnaryOp) and type(node.op) in _UNARY_OPS:
        operand = _safe_eval_node(node.operand, counter)
        result = float(_UNARY_OPS[type(node.op)](operand))
        if not math.isfinite(result) or abs(result) > MAX_ABS_VALUE:
            raise ValueError("Result exceeds allowed magnitude.")
        return result

    if isinstance(node, ast.BinOp) and type(node.op) in _BINARY_OPS:
        left = _safe_eval_node(node.left, counter)
        right = _safe_eval_node(node.right, counter)
        if isinstance(node.op, ast.Div) and abs(right) < 1e-12:
            raise ZeroDivisionError("Division by zero.")
        result = float(_BINARY_OPS[type(node.op)](left, right))
        if not math.isfinite(result) or abs(result) > MAX_ABS_VALUE:
            raise ValueError("Result exceeds allowed magnitude.")
        return result

    raise ValueError("Unsupported operation in expression.")


def _safe_eval_fraction(node: ast.AST, counter: list[int]) -> Fraction:
    counter[0] += 1
    if counter[0] > MAX_AST_NODES:
        raise ValueError("Expression complexity limit exceeded.")
    if isinstance(node, ast.Expression):
        return _safe_eval_fraction(node.body, counter)
    if isinstance(node, ast.Constant) and isinstance(node.value, int) and not isinstance(node.value, bool):
        if abs(node.value) > 10 ** 9:
            raise ValueError("Integer too large.")
        return Fraction(node.value)
    if isinstance(node, ast.UnaryOp) and type(node.op) in _UNARY_OPS:
        return _UNARY_OPS[type(node.op)](_safe_eval_fraction(node.operand, counter))
    if isinstance(node, ast.BinOp) and type(node.op) in _BINARY_OPS:
        left = _safe_eval_fraction(node.left, counter)
        right = _safe_eval_fraction(node.right, counter)
        if isinstance(node.op, ast.Div) and right == 0:
            raise ZeroDivisionError("Division by zero.")
        res = _BINARY_OPS[type(node.op)](left, right)
        if abs(float(res)) > MAX_ABS_VALUE:
            raise ValueError("Result too large.")
        return res
    raise ValueError("Unsupported fraction node.")


def safe_calculate_arithmetic(expr: str) -> float | None:
    """Safely evaluate a bounded arithmetic expression using AST allowlisting."""
    raw = (expr or "").strip()
    if not raw or len(raw) > MAX_EXPR_LENGTH:
        return None
    normalized = raw.replace("×", "*").replace("÷", "/").replace("−", "-")
    try:
        tree = ast.parse(normalized, mode="eval")
        return _safe_eval_node(tree, [0])
    except (SyntaxError, ValueError, ZeroDivisionError, OverflowError, RecursionError):
        return None


def extract_arithmetic_expression(question: str) -> str | None:
    """Extract a standalone simple arithmetic expression from a question, if unambiguous."""
    text = (question or "").strip()
    if not text:
        return None
    # Reject algebraic equations with variables (e.g., "5x - 7 = 28")
    if re.search(r"\d\s*[a-zA-Z]\b|\b[a-zA-Z]\s*[\+\-\*/=]", text):
        return None
    matches = [m.group(1).strip() for m in _EXPR_CANDIDATE_RE.finditer(text)]
    if len(matches) != 1:
        return None
    expr = matches[0]
    # Avoid misreading date strings like "2026-12-27" as subtraction
    if re.fullmatch(r"\d{4}-\d{1,2}-\d{1,2}", expr):
        return None
    return expr


def format_number(val: float) -> str:
    """Format integer-like floats cleanly (88.0 -> '88', 3.5 -> '3.5')."""
    if abs(val - round(val)) < 1e-9:
        return str(int(round(val)))
    return f"{val:.6f}".rstrip("0").rstrip(".")


def parse_numeric_or_fraction(text: str) -> float | None:
    """Parse a plain number, percentage number, or fraction string into a float."""
    raw = (text or "").strip().replace(",", "")
    if not raw:
        return None
    fm = _FRACTION_ONLY_RE.match(raw)
    if fm:
        den = int(fm.group(2))
        if den == 0:
            return None
        return int(fm.group(1)) / den
    if _NUM_ONLY_RE.match(raw):
        cleaned = raw.rstrip("%").strip()
        try:
            return float(cleaned)
        except ValueError:
            return None
    return None


def solve_math_question(question: str) -> MathVerificationResult:
    """Independently solve supported arithmetic, percentage, or fraction questions."""
    text = (question or "").strip()
    if not text or len(text) > 300:
        return MathVerificationResult(solved=False)

    # 1. "X% of Y"
    m = _PCT_OF_RE.search(text)
    if m:
        pct = float(m.group(1))
        base = float(m.group(2).replace(",", ""))
        if abs(pct) <= MAX_ABS_VALUE and abs(base) <= MAX_ABS_VALUE:
            val = (pct / 100.0) * base
            if math.isfinite(val) and abs(val) <= MAX_ABS_VALUE:
                return MathVerificationResult(
                    solved=True,
                    expression=f"{format_number(pct)}% of {format_number(base)}",
                    calculated_value=val,
                    formatted_value=format_number(val),
                    kind="percentage",
                    steps=f"({format_number(pct)} / 100) * {format_number(base)} = {format_number(val)}",
                )

    # 2. "X is what percent of Y"
    m = _WHAT_PCT_OF_RE.search(text)
    if m:
        part = float(m.group(1).replace(",", ""))
        whole = float(m.group(2).replace(",", ""))
        if abs(whole) > 1e-12:
            val = (part / whole) * 100.0
            if math.isfinite(val) and abs(val) <= MAX_ABS_VALUE:
                return MathVerificationResult(
                    solved=True,
                    expression=f"{format_number(part)} / {format_number(whole)} * 100%",
                    calculated_value=val,
                    formatted_value=f"{format_number(val)}%",
                    kind="percentage",
                    steps=f"({format_number(part)} / {format_number(whole)}) * 100 = {format_number(val)}%",
                )

    # 3. "increase X by Y%" / "decrease X by Y%"
    m = _PCT_CHANGE_INC_RE.search(text)
    if m:
        base = float(m.group(1).replace(",", ""))
        pct = float(m.group(2))
        val = base * (1.0 + pct / 100.0)
        if math.isfinite(val) and abs(val) <= MAX_ABS_VALUE:
            return MathVerificationResult(
                solved=True,
                expression=f"{format_number(base)} + {format_number(pct)}%",
                calculated_value=val,
                formatted_value=format_number(val),
                kind="percentage",
                steps=f"{format_number(base)} * (1 + {format_number(pct)}/100) = {format_number(val)}",
            )

    m = _PCT_CHANGE_DEC_RE.search(text)
    if m:
        base = float(m.group(1).replace(",", ""))
        pct = float(m.group(2))
        val = base * (1.0 - pct / 100.0)
        if math.isfinite(val) and abs(val) <= MAX_ABS_VALUE:
            return MathVerificationResult(
                solved=True,
                expression=f"{format_number(base)} - {format_number(pct)}%",
                calculated_value=val,
                formatted_value=format_number(val),
                kind="percentage",
                steps=f"{format_number(base)} * (1 - {format_number(pct)}/100) = {format_number(val)}",
            )

    # 4. Arithmetic / fraction expression
    expr = extract_arithmetic_expression(text)
    if expr:
        calc = safe_calculate_arithmetic(expr)
        if calc is not None:
            norm = expr.replace("×", "*").replace("÷", "/").replace("−", "-")
            frac_str: str | None = None
            kind = "arithmetic"
            if "/" in norm and "." not in norm:
                try:
                    frac = _safe_eval_fraction(ast.parse(norm, mode="eval"), [0])
                    if frac.denominator != 1:
                        frac_str = f"{frac.numerator}/{frac.denominator}"
                        kind = "fraction"
                except Exception:
                    frac_str = None
            steps = f"AST arithmetic evaluation: {norm} = {format_number(calc)}"
            if frac_str:
                steps += f" (exact fraction: {frac_str})"
            return MathVerificationResult(
                solved=True,
                expression=expr,
                calculated_value=calc,
                formatted_value=format_number(calc),
                exact_fraction=frac_str,
                kind=kind,
                steps=steps,
            )

    return MathVerificationResult(solved=False)


def validate_reference_answer(
    question: str,
    expected_answer: str,
    abs_tol: float = 1e-4,
    rel_tol: float = 1e-3,
) -> ReferenceCheckResult:
    """Validate an arithmetic/percentage/fraction expected answer safely."""
    exp_text = (expected_answer or "").strip()
    solved = solve_math_question(question)
    if not solved.solved or solved.calculated_value is None:
        return ReferenceCheckResult(
            verification_type="unverified",
            is_verified=False,
            has_mismatch=False,
            message="User-provided reference (not independently verified).",
        )

    if not exp_text:
        return ReferenceCheckResult(
            verification_type="arithmetic_verified",
            is_verified=True,
            has_mismatch=False,
            expression=solved.expression,
            calculated_value=solved.calculated_value,
            expected_value=None,
            message=f"Independently calculated: {solved.expression} = {solved.formatted_value}.",
            steps=solved.steps,
        )

    expected_num = parse_numeric_or_fraction(exp_text)
    if expected_num is None:
        return ReferenceCheckResult(
            verification_type="unverified",
            is_verified=False,
            has_mismatch=False,
            expression=solved.expression,
            calculated_value=solved.calculated_value,
            message="User-provided reference is non-numeric; independent calculation shown separately.",
            steps=solved.steps,
        )

    if math.isclose(solved.calculated_value, expected_num, abs_tol=abs_tol, rel_tol=rel_tol):
        return ReferenceCheckResult(
            verification_type="arithmetic_verified",
            is_verified=True,
            has_mismatch=False,
            expression=solved.expression,
            calculated_value=solved.calculated_value,
            expected_value=expected_num,
            message=f"Verified calculation: {solved.expression} = {solved.formatted_value}.",
            steps=solved.steps,
        )

    return ReferenceCheckResult(
        verification_type="arithmetic_mismatch",
        is_verified=True,
        has_mismatch=True,
        expression=solved.expression,
        calculated_value=solved.calculated_value,
        expected_value=expected_num,
        message=(
            f"Reference Answer Mismatch: {solved.expression} equals {solved.formatted_value}, "
            f"but the entered expected answer is {format_number(expected_num)}. "
            "This question is excluded from model correctness until corrected."
        ),
        steps=solved.steps,
    )
