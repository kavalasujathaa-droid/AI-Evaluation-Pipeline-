"""Sequential multi-model evaluation runner with heartbeat, resume, and quota-halt safety."""

from __future__ import annotations

import json
import time
from dataclasses import dataclass, field
from typing import Any, Callable

from database.repository import EvalRepository
from datasets.docx_parser import DocumentPassage
from evaluation.scorers import score_response
from evaluation.verification import verify_response
from evaluation.version import EVALUATOR_VERSION
from providers.base import BaseProvider, ProviderResponse
from providers.ollama_provider import get_loaded_ollama_models, unload_ollama_model


@dataclass
class RunTarget:
    """One model target participating in an evaluation run."""

    provider: str
    model_id: str
    display_name: str
    adapter: BaseProvider
    temperature: float = 0.0
    max_tokens: int = 512
    system_prompt: str | None = None


@dataclass
class RunSummary:
    """Summary returned when an evaluation run finishes, cancels, or halts early."""

    run_id: int
    status: str
    is_mock: bool
    total_planned: int
    completed_requests: int
    failed_requests: int
    avg_score: float | None
    avg_latency_ms: float | None
    halted_providers: dict[str, str] = field(default_factory=dict)
    pending_manual_reviews: int = 0
    coverage_ratio: float = 0.0
    success_rate: float | None = None
    total_tokens: int = 0
    cancelled: bool = False
    skipped_duplicates: int = 0
    unloaded_models: list[str] = field(default_factory=list)


ProgressCallback = Callable[[int, int, str, dict[str, Any]], None]


def execute_evaluation_run(
    repo: EvalRepository,
    *,
    run_name: str,
    dataset_id: int | None,
    dataset_name: str,
    questions: list[dict[str, Any]],
    targets: list[RunTarget],
    weights: dict[str, float],
    delay_seconds: float = 1.0,
    numeric_abs_tol: float = 1e-4,
    numeric_rel_tol: float = 1e-3,
    progress_callback: ProgressCallback | None = None,
    cancel_check: Callable[[], bool] | None = None,
    sleep_fn: Callable[[float], None] = time.sleep,
    passages: list[DocumentPassage] | None = None,
    resume_run_id: int | None = None,
    unload_ollama_after_run: bool = False,
) -> RunSummary:
    """Run questions sequentially against each model target with independent verification.

    Guarantees:
    - Never exposes one model's answer to another during generation.
    - Updates `heartbeat_at` after every request for interrupted-run recovery.
    - Prevents duplicate `(provider, model_id, question_id)` requests when resuming.
    - Stops only the affected provider on quota exhaustion/auth error, preserving completed work.
    - Only unloads Ollama models that were NOT already loaded before this run began.
    """
    if not questions:
        raise ValueError("Cannot run evaluation on an empty question list.")
    if not targets:
        raise ValueError("Select at least one model target before starting an evaluation.")

    any_mock = any(t.adapter.is_mock for t in targets)
    all_mock = all(t.adapter.is_mock for t in targets)
    total_planned = len(questions) * len(targets)

    settings_snapshot = {
        "sequential": True,
        "delay_seconds": delay_seconds,
        "numeric_abs_tol": numeric_abs_tol,
        "numeric_rel_tol": numeric_rel_tol,
        "all_mock": all_mock,
        "any_mock": any_mock,
        "has_document_evidence": bool(passages),
        "targets": [
            {
                "provider": t.provider,
                "model_id": t.model_id,
                "display_name": t.display_name,
                "is_mock": t.adapter.is_mock,
                "temperature": t.temperature,
                "max_tokens": t.max_tokens,
            }
            for t in targets
        ],
    }

    already_completed: set[tuple[str, str, str]] = set()
    if resume_run_id is not None:
        run_id = int(resume_run_id)
        already_completed = repo.get_completed_keys_for_run(run_id)
        repo.heartbeat_run(run_id, len(already_completed), 0)
    else:
        run_id = repo.create_run(
            run_name=run_name,
            dataset_id=dataset_id,
            dataset_name=dataset_name,
            is_mock=any_mock,
            evaluator_version=EVALUATOR_VERSION,
            settings=settings_snapshot,
            weights=weights,
            total_questions=len(questions),
        )

    model_db_ids: dict[tuple[str, str], int] = {}
    for target in targets:
        model_db_ids[(target.provider, target.model_id)] = repo.upsert_model(
            provider=target.provider,
            model_id=target.model_id,
            display_name=target.display_name,
            is_free_tier=True,
            is_mock=target.adapter.is_mock,
            default_temperature=target.temperature,
            default_max_tokens=target.max_tokens,
        )

    # Snapshot pre-loaded Ollama models so we never unload something another app is using
    preloaded_ollama: dict[str, set[str]] = {}
    if unload_ollama_after_run:
        for t in targets:
            if t.provider == "ollama":
                base_url = getattr(t.adapter, "base_url", "http://127.0.0.1:11434")
                if base_url not in preloaded_ollama:
                    preloaded_ollama[base_url] = get_loaded_ollama_models(base_url)

    halted_providers: dict[str, str] = {}
    cancelled = False
    step = 0
    completed_requests = len(already_completed)
    failed_requests = 0
    skipped_duplicates = 0
    pending_manual_reviews = 0
    total_tokens = 0
    scores: list[float] = []
    latencies: list[float] = []
    unloaded_models: list[str] = []

    for target in targets:
        if cancelled:
            break
        provider_key = target.provider
        if provider_key in halted_providers:
            step += len(questions)
            continue

        for q_idx, question in enumerate(questions):
            if cancel_check and cancel_check():
                cancelled = True
                break
            step += 1
            qid = str(question["question_id"])
            dedup_key = (target.provider, target.model_id, qid)
            if dedup_key in already_completed:
                skipped_duplicates += 1
                continue

            if progress_callback:
                progress_callback(
                    step - 1,
                    total_planned,
                    f"Evaluating {target.display_name} on {qid} ({step}/{total_planned})",
                    {"provider": target.provider, "model_id": target.model_id, "question_id": qid},
                )

            response: ProviderResponse = target.adapter.generate(
                prompt=question["prompt"],
                temperature=target.temperature,
                max_tokens=target.max_tokens,
                system_prompt=target.system_prompt,
                metadata={
                    "question_id": qid,
                    "expected_answer": question.get("expected_answer", ""),
                    "evaluation_method": question.get("evaluation_method", "auto"),
                    "category": question.get("category", "General knowledge"),
                },
            )

            q_meta = question.get("metadata") or {}
            if isinstance(question.get("metadata_json"), str) and not q_meta:
                try:
                    q_meta = json.loads(question["metadata_json"])
                except (TypeError, ValueError):
                    q_meta = {}
            q_tol = q_meta.get("numeric_tolerance")
            eff_abs_tol = float(q_tol) if q_tol not in (None, "") else numeric_abs_tol

            expected_ans = str(question.get("expected_answer") or "")
            ver = verify_response(
                question=str(question["prompt"]),
                response_text=response.text,
                expected_answer=expected_ans,
                request_success=response.success,
                error_type=response.error_type.value if response.error_type else None,
                error_message=response.error_message,
                passages=passages,
                abs_tol=eff_abs_tol,
                rel_tol=numeric_rel_tol,
                accepted_answers=q_meta.get("accepted_answers"),
            )

            score_res = score_response(
                expected_answer=expected_ans,
                response_text=response.text,
                evaluation_method=str(question.get("evaluation_method") or "auto"),
                question=str(question["prompt"]),
                accepted_answers=q_meta.get("accepted_answers"),
                keywords_override=q_meta.get("keywords"),
                weights=weights,
                numeric_abs_tol=eff_abs_tol,
                numeric_rel_tol=numeric_rel_tol,
                request_success=response.success,
            )

            # Attach v2 independent verification verdict & evidence to persisted record
            score_res.details["verification_status"] = ver.verification_status
            score_res.details["verification_method"] = ver.verification_method
            score_res.details["verification_explanation"] = ver.explanation
            score_res.details["verified_answer"] = ver.verified_answer
            score_res.details["verified_by"] = ver.verified_by
            score_res.details["score_kind"] = ver.score_kind
            score_res.details["question_type"] = ver.question_type
            score_res.details["verification_limitations"] = ver.limitations
            score_res.details["evidence"] = ver.evidence
            score_res.details["attempts"] = response.attempts
            score_res.details["raw_metadata"] = response.raw_metadata
            if ver.verification_status in {"Verified Correct", "Verified Incorrect"} and ver.score is not None:
                score_res.final_score = ver.score
                score_res.is_heuristic = False
            elif ver.verification_status in {"Reference Mismatch", "Incomplete Generation", "Request Failed"}:
                score_res.final_score = None
                score_res.is_heuristic = False

            if resume_run_id is not None:
                repo.delete_failed_response_for_key(run_id, target.provider, target.model_id, qid)

            repo.save_response_and_score(
                run_id=run_id,
                model_db_id=model_db_ids[(target.provider, target.model_id)],
                question={**question, "expected_answer": expected_ans},
                response=response,
                score=score_res,
            )

            if response.success:
                completed_requests += 1
                already_completed.add(dedup_key)
                if response.latency_ms is not None:
                    latencies.append(response.latency_ms)
                if response.total_tokens is not None:
                    total_tokens += int(response.total_tokens)
                if score_res.final_score is not None:
                    scores.append(score_res.final_score)
                elif score_res.evaluation_method == "manual_review":
                    pending_manual_reviews += 1
            else:
                failed_requests += 1
                repo.log_error(
                    run_id=run_id,
                    provider=target.provider,
                    model_id=target.model_id,
                    question_id=qid,
                    error_type=response.error_type.value if response.error_type else "unknown",
                    message=response.error_message or "Unknown provider error",
                )

            repo.heartbeat_run(run_id, completed_requests, failed_requests)

            if progress_callback:
                progress_callback(
                    step,
                    total_planned,
                    f"Saved {target.display_name} on {qid}",
                    {
                        "provider": target.provider,
                        "model_id": target.model_id,
                        "question_id": qid,
                        "success": response.success,
                        "score": score_res.final_score,
                        "verification_status": ver.verification_status,
                        "latency_ms": response.latency_ms,
                    },
                )

            if response.should_halt_provider:
                reason = response.error_message or (
                    f"Stopped {target.provider} due to {response.error_type.value if response.error_type else 'quota'}."
                )
                halted_providers[provider_key] = reason
                step += len(questions) - (q_idx + 1)
                break

            if delay_seconds > 0 and not target.adapter.is_mock and q_idx < len(questions) - 1:
                sleep_fn(delay_seconds)

        # Safe memory release for Ollama models loaded ONLY by this run (8 GB RAM protection)
        if unload_ollama_after_run and target.provider == "ollama":
            base_url = getattr(target.adapter, "base_url", "http://127.0.0.1:11434")
            if target.model_id not in preloaded_ollama.get(base_url, set()):
                if unload_ollama_model(target.model_id, base_url=base_url):
                    unloaded_models.append(target.model_id)

    avg_score = round(sum(scores) / len(scores), 4) if scores else None
    avg_latency = round(sum(latencies) / len(latencies), 1) if latencies else None
    attempted = completed_requests + failed_requests
    coverage_ratio = round(attempted / max(1, total_planned), 4)
    success_rate = round(completed_requests / attempted, 4) if attempted > 0 else None

    if cancelled:
        status = "cancelled"
    elif halted_providers:
        status = "partial_quota"
    elif failed_requests > 0 and completed_requests == 0:
        status = "failed"
    elif failed_requests > 0:
        status = "completed_with_errors"
    else:
        status = "completed"

    repo.finalize_run(
        run_id=run_id,
        status=status,
        completed_requests=completed_requests,
        failed_requests=failed_requests,
        avg_score=avg_score,
        avg_latency_ms=avg_latency,
    )

    return RunSummary(
        run_id=run_id,
        status=status,
        is_mock=any_mock,
        total_planned=total_planned,
        completed_requests=completed_requests,
        failed_requests=failed_requests,
        avg_score=avg_score,
        avg_latency_ms=avg_latency,
        halted_providers=halted_providers,
        pending_manual_reviews=pending_manual_reviews,
        coverage_ratio=coverage_ratio,
        success_rate=success_rate,
        total_tokens=total_tokens,
        cancelled=cancelled,
        skipped_duplicates=skipped_duplicates,
        unloaded_models=unloaded_models,
    )
