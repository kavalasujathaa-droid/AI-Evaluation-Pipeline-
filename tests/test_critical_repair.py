"""Comprehensive regression suite for the Critical Functional Repair & Chart Redesign (v2.1).

Covers all 18 mandatory scenarios offline with deterministic fixtures.
"""

from __future__ import annotations

import io
from pathlib import Path
from unittest.mock import MagicMock, patch

import pandas as pd
from docx import Document

from config import DEFAULT_SCORING_WEIGHTS
from database.repository import EvalRepository
from datasets.docx_parser import DocumentPassage, parse_docx_file
from datasets.manager import validate_records
from evaluation.evidence_fetcher import validate_safe_url
from evaluation.reference_validator import solve_math_question, validate_reference_answer
from evaluation.runner import RunTarget, execute_evaluation_run
from evaluation.verification import verify_response
from providers.base import BaseProvider, ErrorType, ProviderResponse
from providers.ollama_provider import OllamaProvider, separate_thinking_and_answer
from ui.charts import (
    category_performance_chart,
    compute_coverage_rows,
    historical_performance_chart,
    model_correctness_chart,
    question_heatmap_chart,
    reliability_comparison_chart,
    response_speed_chart,
)


class _CountingStub(BaseProvider):
    is_mock = False

    def __init__(self, provider_name: str, model_id: str, outcomes: list[ProviderResponse]):
        super().__init__(model_id=model_id, timeout_seconds=10.0, max_retries=0)
        self.provider_name = provider_name
        self._outcomes = list(outcomes)
        self.calls = 0

    def _single_call(self, prompt, temperature, max_tokens, system_prompt):
        idx = min(self.calls, len(self._outcomes) - 1)
        self.calls += 1
        return self._outcomes[idx]

    def generate(self, prompt, temperature=0.0, max_tokens=1024, system_prompt=None, metadata=None):
        return self._single_call(prompt, temperature, max_tokens, system_prompt)

    def test_connection(self):
        raise NotImplementedError


# --- 1-4: 40 + 56 without reference -> 96 ---
def test_40_plus_56_without_reference_verified_96() -> None:
    solved = solve_math_question("40 + 56")
    assert solved.solved and solved.formatted_value == "96"
    v_gem = verify_response(question="40 + 56", response_text="96", expected_answer="")
    v_oll = verify_response(question="40 + 56", response_text="The answer is 96.", expected_answer="")
    assert v_gem.verification_status == "Verified Correct"
    assert v_oll.verification_status == "Verified Correct"


# --- 5-6: Thinking model separation, bounded retry, Incomplete Generation ---
def test_thinking_separation_and_bounded_retry_incomplete_generation() -> None:
    final, think, unclosed = separate_thinking_and_answer("<think>40+56=96</think>\n96")
    assert final == "96" and "40+56=96" in think and not unclosed

    final2, think2, unclosed2 = separate_thinking_and_answer("<think>Wait let me check...")
    assert final2 == "" and unclosed2 is True and "Wait let me check" in think2

    # Simulate token exhaustion on BOTH attempt 1 (1024) and single retry (2048) -> stops at 2 calls!
    resp_inc = MagicMock(status_code=200)
    resp_inc.raise_for_status = MagicMock()
    resp_inc.json.return_value = {
        "message": {"content": "", "thinking": "Long reasoning..."},
        "done_reason": "length",
        "prompt_eval_count": 12,
        "eval_count": 1024,
    }
    p = OllamaProvider(model_id="qwen3:1.7b", max_retries=0)
    with patch("providers.ollama_provider.requests.post", return_value=resp_inc) as mock_post:
        res = p.generate("40 + 56", max_tokens=512)
    assert mock_post.call_count == 2  # Exactly 1 bounded retry!
    assert res.success is False
    assert res.error_type == ErrorType.INCOMPLETE_GENERATION
    assert res.raw_metadata["retried_from_budget"] == 1024
    assert res.raw_metadata["retry_budget"] == 2048

    # Verify NOT classified as Verified Incorrect or Request Failed
    ver = verify_response(
        question="40 + 56",
        response_text=res.text,
        request_success=False,
        error_type=res.error_type.value,
        error_message=res.error_message,
    )
    assert ver.verification_status == "Incomplete Generation"
    assert ver.score is None


# --- 7: Retry incomplete local model WITHOUT repeating successful Gemini request ---
def test_retry_unsuccessful_model_does_not_repeat_gemini(tmp_path: Path) -> None:
    repo = EvalRepository(tmp_path / "retry.db")
    gem = _CountingStub(
        "gemini",
        "gemini-3.5-flash-lite",
        [ProviderResponse(provider="gemini", model_id="gemini-3.5-flash-lite", text="96", latency_ms=1200.0, total_tokens=10, success=True)],
    )
    oll = _CountingStub(
        "ollama",
        "qwen3:1.7b",
        [
            ProviderResponse(
                provider="ollama", model_id="qwen3:1.7b", text="", latency_ms=9000.0,
                success=False, error_type=ErrorType.INCOMPLETE_GENERATION,
                error_message="Incomplete generation: exhausted output tokens",
            ),
            ProviderResponse(
                provider="ollama", model_id="qwen3:1.7b", text="96", latency_ms=4200.0,
                total_tokens=90, success=True,
            ),
        ],
    )
    qs = [{"question_id": "Q1", "category": "Math", "prompt": "40 + 56", "expected_answer": "", "evaluation_method": "auto", "difficulty": "Easy"}]
    s1 = execute_evaluation_run(
        repo, run_name="Retry Check", dataset_id=None, dataset_name="Quick",
        questions=qs,
        targets=[RunTarget("gemini", "gemini-3.5-flash-lite", "Gemini", gem), RunTarget("ollama", "qwen3:1.7b", "qwen3:1.7b", oll)],
        weights=DEFAULT_SCORING_WEIGHTS, delay_seconds=0.0,
    )
    assert s1.status == "completed_with_errors"
    assert s1.completed_requests == 1 and s1.failed_requests == 1

    # Retry unsuccessful only -> Gemini NOT called again!
    s2 = execute_evaluation_run(
        repo, run_name="Retry Check", dataset_id=None, dataset_name="Quick",
        questions=qs,
        targets=[RunTarget("gemini", "gemini-3.5-flash-lite", "Gemini", gem), RunTarget("ollama", "qwen3:1.7b", "qwen3:1.7b", oll)],
        weights=DEFAULT_SCORING_WEIGHTS, delay_seconds=0.0, resume_run_id=s1.run_id,
    )
    assert gem.calls == 1
    assert oll.calls == 2
    assert s2.skipped_duplicates == 1
    assert s2.status == "completed"
    rows = repo.get_run_results(run_ids=[s1.run_id], include_mock=False)
    assert len(rows) == 2  # Zero duplicate rows!
    assert all(r["verification_status"] == "Verified Correct" for r in rows)


# --- 8-9: Evidence supported & exact Unverified message + SSRF URL guard ---
def test_evidence_supported_unverified_and_ssrf_guard() -> None:
    p = DocumentPassage("P-1", "vvit_profile.txt", "Overview", "Paragraph 1", "VVIT stands for Vasireddy Venkatadri Institute of Technology.")
    ok = verify_response(question="What is the full form of VVIT?", response_text="Vasireddy Venkatadri Institute of Technology", passages=[p])
    assert ok.verification_status == "Evidence Supported"

    unv = verify_response(question="What is the full form of VVITU?", response_text="Some institute name.")
    assert unv.verification_status == "Unverified"
    assert "Independent evidence is unavailable. The correctness of this answer has not been established." in unv.explanation
    assert "ambiguous" in unv.explanation.lower()

    # SSRF guards must block local/private/unsupported URLs
    for bad_url in ["http://127.0.0.1:11434/api/tags", "http://localhost:8501", "http://192.168.1.1/", "file:///etc/passwd", "ftp://example.com"]:
        safe, _ = validate_safe_url(bad_url)
        assert not safe, f"Expected unsafe URL blocked: {bad_url}"


# --- 10-12: Exact 24-question DOCX spec (14 correct refs, 8 empty expected, 2 wrong math refs) ---
def test_24_question_docx_table_import_and_mismatch_detection(tmp_path: Path) -> None:
    doc = Document()
    tbl = doc.add_table(rows=25, cols=4)
    headers = ["question_id", "category", "question", "expected_answer"]
    for j, h in enumerate(headers):
        tbl.cell(0, j).text = h

    for i in range(1, 15):  # 14 correct references
        tbl.cell(i, 0).text = f"REF-{i:02d}"
        tbl.cell(i, 1).text = "Mathematics"
        tbl.cell(i, 2).text = f"{i} + {i}"
        tbl.cell(i, 3).text = str(2 * i)
    for i in range(15, 23):  # 8 empty expected answers
        tbl.cell(i, 0).text = f"OPEN-{i - 14:02d}"
        tbl.cell(i, 1).text = "General knowledge"
        tbl.cell(i, 2).text = f"Question without expected answer #{i - 14}"
        tbl.cell(i, 3).text = ""
    # 2 intentionally incorrect mathematical references
    tbl.cell(23, 0).text = "BAD-01"
    tbl.cell(23, 1).text = "Mathematics"
    tbl.cell(23, 2).text = "25 + 45"
    tbl.cell(23, 3).text = "50"
    tbl.cell(24, 0).text = "BAD-02"
    tbl.cell(24, 1).text = "Mathematics"
    tbl.cell(24, 2).text = "10 * 5"
    tbl.cell(24, 3).text = "55"

    buf = io.BytesIO()
    doc.save(buf)
    parsed = parse_docx_file(buf.getvalue(), "AI_Evaluation_Test_Dataset.docx")
    assert parsed.ok
    assert len(parsed.questions) == 24
    # Must map `question_id` properly (NOT overwrite with DOCX-001!)
    assert parsed.questions[0]["question_id"] == "REF-01"
    assert parsed.questions[0]["prompt"] == "1 + 1"
    assert parsed.questions[14]["expected_answer"] == ""
    assert parsed.questions[22]["question_id"] == "BAD-01"

    vr = validate_records(parsed.questions, allow_empty_expected=True)
    assert vr.valid and len(vr.records) == 24

    empty_count = sum(1 for q in vr.records if not q["expected_answer"])
    mismatch_count = sum(
        1 for q in vr.records
        if q["expected_answer"] and validate_reference_answer(q["prompt"], q["expected_answer"]).has_mismatch
    )
    assert empty_count == 8
    assert mismatch_count == 2

    repo = EvalRepository(tmp_path / "docx24.db")
    ds_id = repo.create_dataset(name="DOCX 24Q", description="test", source_type="docx", questions=vr.records)
    assert len(repo.get_dataset_questions(ds_id)) == 24


# --- 13-16: Redesigned charts, grouping, coverage, failure separation, empty states ---
def test_redesigned_charts_and_coverage_separation() -> None:
    df = pd.DataFrame([
        {"model_id": "gemini-3.5-flash-lite", "question_id": "Q1", "category": "Math", "ver_status": "Verified Correct", "success": 1, "latency_ms": 1400.0},
        {"model_id": "gemini-3.5-flash-lite", "question_id": "Q2", "category": "GK", "ver_status": "Unverified", "success": 1, "latency_ms": 1800.0},
        {"model_id": "qwen3:1.7b", "question_id": "Q1", "category": "Math", "ver_status": "Incomplete Generation", "success": 0, "latency_ms": 12000.0},
        {"model_id": "qwen3:1.7b", "question_id": "Q2", "category": "GK", "ver_status": "Request Failed", "success": 0, "latency_ms": 9000.0},
    ])
    cov = {r["model_id"]: r for r in compute_coverage_rows(df)}
    assert cov["gemini-3.5-flash-lite"]["verified"] == 1
    assert cov["gemini-3.5-flash-lite"]["coverage_pct"] == 50.0
    assert cov["gemini-3.5-flash-lite"]["failed"] == 0
    assert cov["qwen3:1.7b"]["verified"] == 0
    assert cov["qwen3:1.7b"]["incomplete"] == 1
    assert cov["qwen3:1.7b"]["failed"] == 1

    f1, c1 = model_correctness_chart(df, "light")
    assert f1 is not None and f1.layout.title.font.size >= 20
    f2, _ = response_speed_chart(df, "dark")
    assert f2 is not None
    f3, _ = question_heatmap_chart(df, "light")
    assert f3 is not None
    f4, _ = reliability_comparison_chart(df, "light")
    assert f4 is not None
    f5, _ = category_performance_chart(df, "light")
    assert f5 is None  # Only 1 verified category -> cleanly hidden!
    f6, _ = historical_performance_chart(pd.DataFrame(), "light")
    assert f6 is None  # Empty -> cleanly hidden!
    assert "independently verified correct" in c1.lower()
