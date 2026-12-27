"""End-to-end integration tests: runner, quota halt, Colab import, notebook & secrets hygiene."""

from __future__ import annotations

import ast
import json
from pathlib import Path
from typing import Any

from config import BASE_DIR, DEFAULT_SCORING_WEIGHTS
from database.repository import EvalRepository
from evaluation.runner import RunTarget, execute_evaluation_run
from providers.base import BaseProvider, ConnectionTestResult, ErrorType, ProviderResponse
from providers.mock_provider import MockProvider


class _QuotaAfterOneProvider(BaseProvider):
    """Test double that succeeds once, then simulates quota exhaustion."""

    provider_name = "gemini"
    is_mock = False

    def __init__(self) -> None:
        super().__init__(model_id="gemini-test", max_retries=0)
        self.calls = 0

    def generate(
        self,
        prompt: str,
        temperature: float = 0.0,
        max_tokens: int = 512,
        system_prompt: str | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> ProviderResponse:
        self.calls += 1
        if self.calls == 1:
            return ProviderResponse(
                provider="gemini",
                model_id="gemini-test",
                text="Tokyo",
                latency_ms=120.0,
                prompt_tokens=10,
                completion_tokens=2,
                total_tokens=12,
                success=True,
                is_mock=False,
            )
        return ProviderResponse(
            provider="gemini",
            model_id="gemini-test",
            latency_ms=80.0,
            success=False,
            is_mock=False,
            error_type=ErrorType.QUOTA_EXCEEDED,
            error_message="429 quota exhausted",
            quota_exhausted=True,
        )

    def test_connection(self) -> ConnectionTestResult:
        return ConnectionTestResult(ok=True, provider="gemini", model_id="gemini-test", message="ok")


def test_full_mock_run_persists_metrics_and_exports(tmp_path: Path) -> None:
    repo = EvalRepository(tmp_path / "e2e.db")
    repo.seed_defaults()
    ds = repo.list_datasets()[0]
    questions = repo.get_dataset_questions(ds["id"])[:6]

    targets = [
        RunTarget("mock", "mock-alpha-v1", "Mock Alpha", MockProvider("mock-alpha-v1")),
        RunTarget("mock", "mock-gamma-v1", "Mock Gamma", MockProvider("mock-gamma-v1")),
    ]
    summary = execute_evaluation_run(
        repo,
        run_name="E2E Mock Check",
        dataset_id=ds["id"],
        dataset_name=ds["name"],
        questions=questions,
        targets=targets,
        weights=DEFAULT_SCORING_WEIGHTS,
        delay_seconds=0.0,
    )

    assert summary.status == "completed"
    assert summary.is_mock is True
    assert summary.completed_requests == 12
    assert summary.failed_requests == 0

    metrics = repo.get_dashboard_metrics(include_mock=True)
    assert metrics["total_runs"] == 1
    assert metrics["successful_requests"] == 12

    # Mock runs must not leak into live-only metrics
    live_metrics = repo.get_dashboard_metrics(include_mock=False)
    assert live_metrics["total_runs"] == 0

    lb = repo.get_leaderboard(include_mock=True)
    assert len(lb) == 2

    # Round-trip Colab import
    exported_json = json.loads(repo.export_run_json([summary.run_id]).decode("utf-8"))
    imported_id = repo.import_colab_run(exported_json)
    assert imported_id != summary.run_id
    assert len(repo.get_run_results([imported_id])) == 12

    # Duplicate Colab re-import must be rejected cleanly
    import pytest

    with pytest.raises(ValueError, match="Duplicate Colab export"):
        repo.import_colab_run(exported_json)


def test_quota_exhaustion_halts_only_affected_provider_and_preserves_data(tmp_path: Path) -> None:
    repo = EvalRepository(tmp_path / "quota.db")
    questions = [
        {"question_id": "Q1", "category": "General knowledge", "prompt": "Capital?", "expected_answer": "Tokyo", "evaluation_method": "exact_match"},
        {"question_id": "Q2", "category": "General knowledge", "prompt": "Capital 2?", "expected_answer": "Paris", "evaluation_method": "exact_match"},
        {"question_id": "Q3", "category": "General knowledge", "prompt": "Capital 3?", "expected_answer": "Rome", "evaluation_method": "exact_match"},
    ]
    quota_provider = _QuotaAfterOneProvider()
    targets = [
        RunTarget("gemini", "gemini-test", "Gemini Test", quota_provider),
        RunTarget("mock", "mock-alpha-v1", "Mock Alpha", MockProvider("mock-alpha-v1")),
    ]
    summary = execute_evaluation_run(
        repo,
        run_name="Quota Halt Test",
        dataset_id=None,
        dataset_name="Quota Set",
        questions=questions,
        targets=targets,
        weights=DEFAULT_SCORING_WEIGHTS,
        delay_seconds=0.0,
    )

    assert summary.status == "partial_quota"
    assert "gemini" in summary.halted_providers
    # Must stop on 2nd call — never sends Q3 to exhausted provider
    assert quota_provider.calls == 2
    # Preserved 1 Gemini success + 3 Mock successes = 4 successes, 1 logged failure
    assert summary.completed_requests == 4
    assert summary.failed_requests == 1
    errors = repo.list_errors(run_id=summary.run_id, provider="gemini")
    assert len(errors) == 1
    assert errors[0]["error_type"] == "quota_exceeded"


def test_colab_notebook_valid_json_and_python_syntax() -> None:
    nb_path = BASE_DIR / "notebooks" / "AI_Evaluation_Pipeline.ipynb"
    assert nb_path.exists()
    nb = json.loads(nb_path.read_text(encoding="utf-8"))
    assert nb["nbformat"] == 4
    code_cells = [c for c in nb["cells"] if c["cell_type"] == "code"]
    assert len(code_cells) >= 7
    for cell in code_cells:
        src = "".join(cell["source"])
        # Strip notebook magic lines like %pip before AST parsing
        cleaned = "\n".join(line for line in src.splitlines() if not line.lstrip().startswith("%"))
        ast.parse(cleaned)


def test_no_hardcoded_api_keys_in_source() -> None:
    import re

    secret_patterns = (
        re.compile(r"AIza[A-Za-z0-9_-]{20,}"),
        re.compile(r"sk-proj-[A-Za-z0-9_-]{16,}"),
        re.compile(r"sk-ant-[A-Za-z0-9_-]{16,}"),
    )
    for folder in (BASE_DIR, BASE_DIR / "providers", BASE_DIR / "evaluation", BASE_DIR / "datasets", BASE_DIR / "database", BASE_DIR / "ui"):
        for py in folder.glob("*.py"):
            content = py.read_text(encoding="utf-8")
            for pat in secret_patterns:
                assert pat.search(content) is None, f"Potential secret token found in {py.name}"


def test_cancellation_and_coverage_metrics_preserve_partial_results(tmp_path: Path) -> None:
    repo = EvalRepository(tmp_path / "cancel.db")
    questions = [
        {"question_id": "Q1", "category": "General knowledge", "prompt": "Capital?", "expected_answer": "Tokyo", "evaluation_method": "exact_match"},
        {"question_id": "Q2", "category": "Text summarization", "prompt": "Summarize.", "expected_answer": "Ref.", "evaluation_method": "manual_review"},
        {"question_id": "Q3", "category": "Mathematics", "prompt": "2+2?", "expected_answer": "4", "evaluation_method": "numeric"},
    ]
    calls = {"n": 0}

    def cancel_after_two() -> bool:
        calls["n"] += 1
        return calls["n"] > 2

    summary = execute_evaluation_run(
        repo,
        run_name="Cancel Check",
        dataset_id=None,
        dataset_name="Cancel Set",
        questions=questions,
        targets=[RunTarget("mock", "mock-alpha-v1", "Mock Alpha", MockProvider("mock-alpha-v1"))],
        weights=DEFAULT_SCORING_WEIGHTS,
        delay_seconds=0.0,
        cancel_check=cancel_after_two,
    )
    assert summary.status == "cancelled"
    assert summary.cancelled is True
    assert summary.completed_requests == 2
    assert summary.failed_requests == 0
    assert summary.pending_manual_reviews == 1
    assert round(summary.coverage_ratio, 2) == 0.67
    assert summary.success_rate == 1.0
    # Only Q1 (exact_match) contributed to avg_score; Q2 (manual_review) excluded
    rows = repo.get_run_results([summary.run_id])
    assert len(rows) == 2
    assert summary.avg_score == rows[0]["final_score"]
