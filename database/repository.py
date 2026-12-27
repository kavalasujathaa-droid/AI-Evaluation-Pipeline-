"""Parameterized SQLite repository for datasets, models, runs, scores, and logs.

Never stores API keys or credentials.
"""

from __future__ import annotations

import csv
import hashlib
import io
import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from evaluation.scorers import ScoreResult

from config import FREE_TIER_MODELS
from database.schema import REQUIRED_TABLES, clear_init_cache, connect, init_database
from evaluation.version import EVALUATOR_VERSION
from providers.base import ProviderResponse


def _utc_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


class EvalRepository:
    """Data access layer wrapping SQLite operations safely."""

    def __init__(self, db_path: Path) -> None:
        self.db_path = Path(db_path)
        clear_init_cache(self.db_path)
        init_database(self.db_path, force=True)

    def _conn(self):
        return connect(self.db_path)

    # ------------------------------------------------------------------
    # Seeding (idempotent; never inserts fake evaluation runs)
    # ------------------------------------------------------------------
    def seed_defaults(self) -> None:
        """Register verified cloud free-tier models and the bundled 36-question sample dataset.

        Checks existing rows in a single connection so warm startups perform zero
        redundant writes. Hardcoded Ollama and mock models are NOT seeded.
        """
        with self._conn() as conn:
            existing_models = {
                (str(r["provider"]), str(r["model_id"]))
                for r in conn.execute("SELECT provider, model_id FROM models").fetchall()
            }
            has_default_ds = (
                conn.execute(
                    "SELECT 1 FROM datasets WHERE name = ? LIMIT 1",
                    ("Default Benchmark (36 Questions)",),
                ).fetchone()
                is not None
            )

        for provider, items in FREE_TIER_MODELS.items():
            for item in items:
                if (provider, item["model_id"]) not in existing_models:
                    self.upsert_model(
                        provider=provider,
                        model_id=item["model_id"],
                        display_name=item["display_name"],
                        is_free_tier=True,
                        is_mock=False,
                        notes=item.get("notes", ""),
                    )

        if not has_default_ds:
            try:
                from datasets.manager import load_sample_questions

                sample = load_sample_questions()
                self.create_dataset(
                    name="Default Benchmark (36 Questions)",
                    description=(
                        "Original 36-question starter dataset across 6 categories: "
                        "General knowledge, Mathematics, Programming, Logical reasoning, "
                        "Text summarization, and Instruction following."
                    ),
                    source_type="sample",
                    questions=sample,
                )
            except Exception as exc:
                self.log_error(
                    run_id=None,
                    provider="system",
                    model_id="",
                    question_id="",
                    error_type="seed_error",
                    message=f"Could not seed sample dataset: {exc}",
                )

    # ------------------------------------------------------------------
    # Models
    # ------------------------------------------------------------------
    def upsert_model(
        self,
        *,
        provider: str,
        model_id: str,
        display_name: str,
        is_free_tier: bool = True,
        is_mock: bool = False,
        default_temperature: float = 0.0,
        default_max_tokens: int = 512,
        notes: str = "",
    ) -> int:
        now = _utc_now()
        with self._conn() as conn:
            conn.execute(
                """
                INSERT INTO models (
                    provider, model_id, display_name, is_free_tier, is_mock,
                    default_temperature, default_max_tokens, notes, created_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(provider, model_id) DO UPDATE SET
                    display_name = excluded.display_name,
                    is_free_tier = excluded.is_free_tier,
                    is_mock = excluded.is_mock,
                    default_temperature = excluded.default_temperature,
                    default_max_tokens = excluded.default_max_tokens,
                    notes = CASE WHEN excluded.notes != '' THEN excluded.notes ELSE models.notes END
                """,
                (
                    provider.strip().lower(),
                    model_id.strip(),
                    display_name.strip(),
                    int(is_free_tier),
                    int(is_mock),
                    float(default_temperature),
                    int(default_max_tokens),
                    notes.strip(),
                    now,
                ),
            )
            row = conn.execute(
                "SELECT id FROM models WHERE provider = ? AND model_id = ?",
                (provider.strip().lower(), model_id.strip()),
            ).fetchone()
            return int(row["id"])

    def list_models(self, provider: str | None = None) -> list[dict[str, Any]]:
        with self._conn() as conn:
            if provider:
                rows = conn.execute(
                    "SELECT * FROM models WHERE provider = ? ORDER BY display_name",
                    (provider.strip().lower(),),
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT * FROM models ORDER BY provider, display_name"
                ).fetchall()
            return [dict(r) for r in rows]

    def delete_model(self, model_db_id: int) -> None:
        with self._conn() as conn:
            conn.execute("DELETE FROM models WHERE id = ?", (int(model_db_id),))

    # ------------------------------------------------------------------
    # Datasets & Questions
    # ------------------------------------------------------------------
    def create_dataset(
        self,
        *,
        name: str,
        description: str,
        source_type: str,
        questions: list[dict[str, Any]],
    ) -> int:
        now = _utc_now()
        clean_name = name.strip()
        if not clean_name:
            raise ValueError("Dataset name cannot be empty.")

        with self._conn() as conn:
            cur = conn.execute(
                """
                INSERT INTO datasets (name, description, source_type, question_count, created_at)
                VALUES (?, ?, ?, ?, ?)
                """,
                (clean_name, description.strip(), source_type, len(questions), now),
            )
            dataset_id = int(cur.lastrowid)

            for q in questions:
                meta_json = json.dumps(q.get("metadata", {}), ensure_ascii=False)
                conn.execute(
                    """
                    INSERT INTO test_questions (
                        dataset_id, question_id, category, prompt, expected_answer,
                        evaluation_method, difficulty, metadata_json, created_at, updated_at
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        dataset_id,
                        str(q["question_id"]).strip(),
                        str(q["category"]).strip(),
                        str(q["prompt"]).strip(),
                        str(q["expected_answer"]).strip(),
                        str(q["evaluation_method"]).strip(),
                        str(q["difficulty"]).strip(),
                        meta_json,
                        now,
                        now,
                    ),
                )
            return dataset_id

    def list_datasets(self) -> list[dict[str, Any]]:
        with self._conn() as conn:
            rows = conn.execute("SELECT * FROM datasets ORDER BY id DESC").fetchall()
            return [dict(r) for r in rows]

    def get_dataset_questions(self, dataset_id: int) -> list[dict[str, Any]]:
        with self._conn() as conn:
            rows = conn.execute(
                """
                SELECT id, dataset_id, question_id, category, prompt, expected_answer,
                       evaluation_method, difficulty, metadata_json, created_at, updated_at
                FROM test_questions
                WHERE dataset_id = ?
                ORDER BY id ASC
                """,
                (int(dataset_id),),
            ).fetchall()
            return [dict(r) for r in rows]

    def add_question(self, dataset_id: int, question: dict[str, Any]) -> int:
        now = _utc_now()
        with self._conn() as conn:
            cur = conn.execute(
                """
                INSERT INTO test_questions (
                    dataset_id, question_id, category, prompt, expected_answer,
                    evaluation_method, difficulty, metadata_json, created_at, updated_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    int(dataset_id),
                    str(question["question_id"]).strip(),
                    str(question["category"]).strip(),
                    str(question["prompt"]).strip(),
                    str(question["expected_answer"]).strip(),
                    str(question["evaluation_method"]).strip(),
                    str(question["difficulty"]).strip(),
                    json.dumps(question.get("metadata", {}), ensure_ascii=False),
                    now,
                    now,
                ),
            )
            self._sync_question_count(conn, int(dataset_id))
            return int(cur.lastrowid)

    def update_question(self, db_id: int, question: dict[str, Any]) -> None:
        now = _utc_now()
        with self._conn() as conn:
            conn.execute(
                """
                UPDATE test_questions
                SET question_id = ?, category = ?, prompt = ?, expected_answer = ?,
                    evaluation_method = ?, difficulty = ?, updated_at = ?
                WHERE id = ?
                """,
                (
                    str(question["question_id"]).strip(),
                    str(question["category"]).strip(),
                    str(question["prompt"]).strip(),
                    str(question["expected_answer"]).strip(),
                    str(question["evaluation_method"]).strip(),
                    str(question["difficulty"]).strip(),
                    now,
                    int(db_id),
                ),
            )

    def delete_question(self, db_id: int) -> None:
        with self._conn() as conn:
            row = conn.execute(
                "SELECT dataset_id FROM test_questions WHERE id = ?",
                (int(db_id),),
            ).fetchone()
            conn.execute("DELETE FROM test_questions WHERE id = ?", (int(db_id),))
            if row:
                self._sync_question_count(conn, int(row["dataset_id"]))

    def delete_dataset(self, dataset_id: int) -> None:
        with self._conn() as conn:
            conn.execute("DELETE FROM datasets WHERE id = ?", (int(dataset_id),))

    @staticmethod
    def _sync_question_count(conn, dataset_id: int) -> None:
        count = conn.execute(
            "SELECT COUNT(*) AS c FROM test_questions WHERE dataset_id = ?",
            (dataset_id,),
        ).fetchone()["c"]
        conn.execute(
            "UPDATE datasets SET question_count = ? WHERE id = ?",
            (int(count), dataset_id),
        )

    # ------------------------------------------------------------------
    # Evaluation Runs, Responses & Scores
    # ------------------------------------------------------------------
    def create_run(
        self,
        *,
        run_name: str,
        dataset_id: int | None,
        dataset_name: str,
        is_mock: bool,
        evaluator_version: str,
        settings: dict[str, Any],
        weights: dict[str, float],
        total_questions: int,
    ) -> int:
        now = _utc_now()
        with self._conn() as conn:
            cur = conn.execute(
                """
                INSERT INTO evaluation_runs (
                    run_name, dataset_id, dataset_name, status, is_mock,
                    evaluator_version, settings_json, weights_json,
                    total_questions, started_at, heartbeat_at
                )
                VALUES (?, ?, ?, 'running', ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    run_name.strip(),
                    dataset_id,
                    dataset_name.strip(),
                    int(is_mock),
                    evaluator_version,
                    json.dumps(settings, ensure_ascii=False),
                    json.dumps(weights, ensure_ascii=False),
                    int(total_questions),
                    now,
                    now,
                ),
            )
            return int(cur.lastrowid)

    def heartbeat_run(self, run_id: int, completed_requests: int, failed_requests: int) -> None:
        """Update run progress heartbeat so interrupted runs can be detected cleanly."""
        now = _utc_now()
        with self._conn() as conn:
            conn.execute(
                """
                UPDATE evaluation_runs
                SET heartbeat_at = ?, completed_requests = ?, failed_requests = ?
                WHERE id = ? AND status = 'running'
                """,
                (now, int(completed_requests), int(failed_requests), int(run_id)),
            )

    def recover_interrupted_runs(self, stale_after_seconds: int = 120) -> list[int]:
        """Mark genuinely abandoned `running` runs as `interrupted` without deleting rows."""
        now_dt = datetime.now(timezone.utc)
        now_iso = now_dt.replace(microsecond=0).isoformat()
        recovered: list[int] = []
        with self._conn() as conn:
            rows = conn.execute(
                "SELECT id, started_at, heartbeat_at FROM evaluation_runs WHERE status = 'running'"
            ).fetchall()
            for r in rows:
                ref_ts = r["heartbeat_at"] or r["started_at"]
                is_stale = True
                if ref_ts:
                    try:
                        parsed = datetime.fromisoformat(str(ref_ts).replace("Z", "+00:00"))
                        if parsed.tzinfo is None:
                            parsed = parsed.replace(tzinfo=timezone.utc)
                        age = (now_dt - parsed).total_seconds()
                        is_stale = age >= stale_after_seconds
                    except ValueError:
                        is_stale = True
                if is_stale:
                    rid = int(r["id"])
                    counts = conn.execute(
                        """
                        SELECT
                            SUM(CASE WHEN success = 1 THEN 1 ELSE 0 END) AS ok_c,
                            SUM(CASE WHEN success = 0 THEN 1 ELSE 0 END) AS fail_c,
                            AVG(CASE WHEN success = 1 THEN latency_ms END) AS avg_lat
                        FROM ai_responses WHERE run_id = ?
                        """,
                        (rid,),
                    ).fetchone()
                    avg_s = conn.execute(
                        """
                        SELECT AVG(s.final_score) AS avg_sc
                        FROM evaluation_scores s JOIN ai_responses r ON r.id = s.response_id
                        WHERE s.run_id = ? AND r.success = 1 AND s.final_score IS NOT NULL
                        """,
                        (rid,),
                    ).fetchone()
                    conn.execute(
                        """
                        UPDATE evaluation_runs
                        SET status = 'interrupted',
                            completed_requests = ?,
                            failed_requests = ?,
                            avg_score = ?,
                            avg_latency_ms = ?,
                            finished_at = COALESCE(finished_at, ?)
                        WHERE id = ?
                        """,
                        (
                            int(counts["ok_c"] or 0),
                            int(counts["fail_c"] or 0),
                            round(float(avg_s["avg_sc"]), 4) if avg_s and avg_s["avg_sc"] is not None else None,
                            round(float(counts["avg_lat"]), 1) if counts and counts["avg_lat"] is not None else None,
                            now_iso,
                            rid,
                        ),
                    )
                    recovered.append(rid)
        return recovered

    def get_completed_keys_for_run(self, run_id: int) -> set[tuple[str, str, str]]:
        """Return `(provider, model_id, question_id)` triples already saved with success=1."""
        with self._conn() as conn:
            rows = conn.execute(
                "SELECT provider, model_id, question_id FROM ai_responses WHERE run_id = ? AND success = 1",
                (int(run_id),),
            ).fetchall()
            return {(str(r["provider"]), str(r["model_id"]), str(r["question_id"])) for r in rows}

    def delete_failed_response_for_key(self, run_id: int, provider: str, model_id: str, question_id: str) -> None:
        """Remove prior unsuccessful attempt(s) for `(run_id, provider, model_id, question_id)` before retry."""
        with self._conn() as conn:
            conn.execute(
                """
                DELETE FROM ai_responses
                WHERE run_id = ? AND provider = ? AND model_id = ? AND question_id = ? AND success = 0
                """,
                (int(run_id), str(provider), str(model_id), str(question_id)),
            )

    def reverify_response_with_evidence(
        self,
        response_id: int,
        *,
        passages: list[Any] | None = None,
        expected_answer: str | None = None,
    ) -> dict[str, Any]:
        """Re-verify an already-saved response with new evidence/reference (0 model generation calls)."""
        from evaluation.verification import verify_response

        now = _utc_now()
        with self._conn() as conn:
            row = conn.execute(
                """
                SELECT r.id, r.run_id, r.prompt, r.expected_answer, r.response_text, r.success,
                       r.error_type, r.error_message, s.details_json, s.review_revision
                FROM ai_responses r JOIN evaluation_scores s ON s.response_id = r.id
                WHERE r.id = ?
                """,
                (int(response_id),),
            ).fetchone()
            if not row:
                raise ValueError(f"Response ID {response_id} not found.")
            new_exp = (expected_answer if expected_answer is not None else str(row["expected_answer"] or "")).strip()
            ver = verify_response(
                question=str(row["prompt"] or ""),
                response_text=str(row["response_text"] or ""),
                expected_answer=new_exp,
                request_success=bool(row["success"]),
                error_type=row["error_type"],
                error_message=row["error_message"],
                passages=passages,
            )
            try:
                det = json.loads(row["details_json"] or "{}")
            except (TypeError, ValueError):
                det = {}
            det["verification_status"] = ver.verification_status
            det["verification_method"] = ver.verification_method
            det["verification_explanation"] = ver.explanation
            det["verified_answer"] = ver.verified_answer
            det["verified_by"] = ver.verified_by
            det["verification_limitations"] = ver.limitations
            det["evidence"] = ver.evidence
            det["reverified_at"] = now
            new_rev = int(row["review_revision"] or 0) + 1
            conn.execute("UPDATE ai_responses SET expected_answer = ? WHERE id = ?", (new_exp, int(response_id)))
            conn.execute(
                """
                UPDATE evaluation_scores
                SET verification_status = ?, evidence_json = ?, final_score = ?,
                    details_json = ?, review_revision = ?, scored_at = ?
                WHERE response_id = ?
                """,
                (
                    ver.verification_status,
                    json.dumps(ver.evidence or {}, ensure_ascii=False),
                    ver.score,
                    json.dumps(det, ensure_ascii=False),
                    new_rev,
                    now,
                    int(response_id),
                ),
            )
            return {"status": ver.verification_status, "explanation": ver.explanation, "score": ver.score}

    def save_document(
        self,
        *,
        name: str,
        source_type: str,
        passages: list[dict[str, Any]],
        full_text: str,
    ) -> int:
        """Persist an uploaded reference document locally without duplicates."""
        digest = hashlib.sha256((full_text or "").encode("utf-8", errors="ignore")).hexdigest()[:24]
        now = _utc_now()
        with self._conn() as conn:
            existing = conn.execute("SELECT id FROM documents WHERE content_hash = ?", (digest,)).fetchone()
            if existing:
                return int(existing["id"])
            cur = conn.execute(
                """
                INSERT INTO documents (name, source_type, content_hash, passages_json, full_text, passage_count, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    name.strip()[:120],
                    source_type.strip().lower(),
                    digest,
                    json.dumps(passages, ensure_ascii=False),
                    full_text[:200000],
                    len(passages),
                    now,
                ),
            )
            return int(cur.lastrowid)

    def list_documents(self) -> list[dict[str, Any]]:
        with self._conn() as conn:
            rows = conn.execute(
                "SELECT id, name, source_type, passage_count, created_at FROM documents ORDER BY id DESC"
            ).fetchall()
            return [dict(r) for r in rows]

    def get_document(self, doc_id: int) -> dict[str, Any] | None:
        with self._conn() as conn:
            row = conn.execute("SELECT * FROM documents WHERE id = ?", (int(doc_id),)).fetchone()
            return dict(row) if row else None

    def delete_document(self, doc_id: int) -> None:
        with self._conn() as conn:
            conn.execute("DELETE FROM documents WHERE id = ?", (int(doc_id),))

    def save_response_and_score(
        self,
        *,
        run_id: int,
        model_db_id: int | None,
        question: dict[str, Any],
        response: ProviderResponse,
        score: ScoreResult,
    ) -> int:
        now = _utc_now()
        with self._conn() as conn:
            cur = conn.execute(
                """
                INSERT INTO ai_responses (
                    run_id, model_db_id, provider, model_id, question_id, category,
                    prompt, expected_answer, response_text, latency_ms,
                    prompt_tokens, completion_tokens, total_tokens,
                    success, is_mock, error_type, error_message, created_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    int(run_id),
                    model_db_id,
                    response.provider,
                    response.model_id,
                    str(question["question_id"]),
                    str(question["category"]),
                    str(question["prompt"]),
                    str(question["expected_answer"]),
                    response.text,
                    response.latency_ms,
                    response.prompt_tokens,
                    response.completion_tokens,
                    response.total_tokens,
                    int(response.success),
                    int(response.is_mock),
                    response.error_type.value if response.error_type else None,
                    response.error_message,
                    now,
                ),
            )
            response_id = int(cur.lastrowid)

            conn.execute(
                """
                INSERT INTO evaluation_scores (
                    response_id, run_id, evaluation_method, is_heuristic,
                    exact_match_score, numeric_score, keyword_score, similarity_score,
                    precision_score, recall_score, f1_score,
                    auto_score, manual_score, manual_notes, final_score,
                    verification_status, evidence_json,
                    details_json, evaluator_version, scored_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    response_id,
                    int(run_id),
                    score.evaluation_method,
                    int(score.is_heuristic),
                    score.exact_match_score,
                    score.numeric_score,
                    score.keyword_score,
                    score.similarity_score,
                    score.precision_score,
                    score.recall_score,
                    score.f1_score,
                    score.auto_score,
                    score.manual_score,
                    "",
                    score.final_score,
                    str(score.details.get("verification_status") or ""),
                    json.dumps(score.details.get("evidence") or {}, ensure_ascii=False),
                    json.dumps(score.details, ensure_ascii=False),
                    score.evaluator_version,
                    now,
                ),
            )
            return response_id

    def finalize_run(
        self,
        *,
        run_id: int,
        status: str,
        completed_requests: int,
        failed_requests: int,
        avg_score: float | None,
        avg_latency_ms: float | None,
    ) -> None:
        now = _utc_now()
        with self._conn() as conn:
            conn.execute(
                """
                UPDATE evaluation_runs
                SET status = ?, completed_requests = ?, failed_requests = ?,
                    avg_score = ?, avg_latency_ms = ?, finished_at = ?
                WHERE id = ?
                """,
                (
                    status,
                    int(completed_requests),
                    int(failed_requests),
                    avg_score,
                    avg_latency_ms,
                    now,
                    int(run_id),
                ),
            )

    def rescore_response(
        self,
        response_id: int,
        *,
        expected_answer: str | None = None,
        evaluation_method: str | None = None,
        weights: dict[str, float] | None = None,
        numeric_abs_tol: float = 1e-4,
        accepted_answers: list[str] | str | None = None,
    ) -> ScoreResult:
        """Re-score an already-stored AI response WITHOUT calling any API.

        Preserves the original `response_text`, increments revision count in
        `details_json`, and recomputes the parent run's `avg_score`.
        """
        now = _utc_now()
        with self._conn() as conn:
            row = conn.execute(
                """
                SELECT r.id, r.run_id, r.prompt, r.expected_answer, r.response_text, r.success,
                       s.evaluation_method, s.details_json
                FROM ai_responses r
                JOIN evaluation_scores s ON s.response_id = r.id
                WHERE r.id = ?
                """,
                (int(response_id),),
            ).fetchone()
            if not row:
                raise ValueError(f"Response ID {response_id} not found.")

            run_id = int(row["run_id"])
            new_expected = (expected_answer if expected_answer is not None else row["expected_answer"]).strip()
            req_method = (evaluation_method or row["evaluation_method"] or "auto").strip().lower()

            try:
                old_det = json.loads(row["details_json"] or "{}")
            except (TypeError, ValueError):
                old_det = {}
            revision = int(old_det.get("revision", 1)) + 1

            from evaluation.scorers import score_response
            from evaluation.verification import verify_response

            new_score = score_response(
                expected_answer=new_expected,
                response_text=str(row["response_text"] or ""),
                evaluation_method=req_method,
                question=str(row["prompt"] or ""),
                accepted_answers=accepted_answers,
                weights=weights,
                numeric_abs_tol=numeric_abs_tol,
                request_success=bool(row["success"]),
            )
            ver = verify_response(
                question=str(row["prompt"] or ""),
                response_text=str(row["response_text"] or ""),
                expected_answer=new_expected,
                request_success=bool(row["success"]),
                abs_tol=numeric_abs_tol,
                accepted_answers=accepted_answers if isinstance(accepted_answers, list) else None,
            )
            new_score.details["verification_status"] = ver.verification_status
            new_score.details["verification_method"] = ver.verification_method
            new_score.details["verification_explanation"] = ver.explanation
            new_score.details["verified_answer"] = ver.verified_answer
            new_score.details["verified_by"] = ver.verified_by
            new_score.details["evidence"] = ver.evidence
            new_score.details["revision"] = revision
            new_score.details["rescored_at"] = now
            new_score.details["previous_expected_answer"] = row["expected_answer"]

            conn.execute(
                "UPDATE ai_responses SET expected_answer = ? WHERE id = ?",
                (new_expected, int(response_id)),
            )
            conn.execute(
                """
                UPDATE evaluation_scores
                SET evaluation_method = ?, is_heuristic = ?,
                    exact_match_score = ?, numeric_score = ?, keyword_score = ?,
                    similarity_score = ?, precision_score = ?, recall_score = ?, f1_score = ?,
                    auto_score = ?, manual_score = NULL, final_score = ?,
                    verification_status = ?, evidence_json = ?,
                    details_json = ?, evaluator_version = ?, scored_at = ?
                WHERE response_id = ?
                """,
                (
                    new_score.evaluation_method,
                    int(new_score.is_heuristic),
                    new_score.exact_match_score,
                    new_score.numeric_score,
                    new_score.keyword_score,
                    new_score.similarity_score,
                    new_score.precision_score,
                    new_score.recall_score,
                    new_score.f1_score,
                    new_score.auto_score,
                    new_score.final_score,
                    ver.verification_status,
                    json.dumps(ver.evidence or {}, ensure_ascii=False),
                    json.dumps(new_score.details, ensure_ascii=False),
                    new_score.evaluator_version,
                    now,
                    int(response_id),
                ),
            )
            avg_row = conn.execute(
                """
                SELECT AVG(s.final_score) AS avg_s
                FROM evaluation_scores s
                JOIN ai_responses r ON r.id = s.response_id
                WHERE s.run_id = ? AND r.success = 1 AND s.final_score IS NOT NULL
                """,
                (run_id,),
            ).fetchone()
            new_avg = round(float(avg_row["avg_s"]), 4) if avg_row and avg_row["avg_s"] is not None else None
            conn.execute("UPDATE evaluation_runs SET avg_score = ? WHERE id = ?", (new_avg, run_id))
            return new_score

    def update_manual_review(
        self,
        response_id: int,
        manual_score: float,
        notes: str = "",
    ) -> None:
        """Persist human review score (0.0 to 1.0) and recompute run average."""
        clamped = round(max(0.0, min(1.0, float(manual_score))), 4)
        now = _utc_now()
        with self._conn() as conn:
            row = conn.execute(
                "SELECT run_id, review_revision FROM evaluation_scores WHERE response_id = ?",
                (int(response_id),),
            ).fetchone()
            if not row:
                raise ValueError(f"Response ID {response_id} not found.")
            run_id = int(row["run_id"])
            next_rev = int(row["review_revision"] or 0) + 1
            conn.execute(
                """
                UPDATE evaluation_scores
                SET manual_score = ?, manual_notes = ?, final_score = ?,
                    review_updated_at = ?, review_revision = ?, scored_at = ?
                WHERE response_id = ?
                """,
                (clamped, notes.strip(), clamped, now, next_rev, now, int(response_id)),
            )
            avg_row = conn.execute(
                """
                SELECT AVG(s.final_score) AS avg_s
                FROM evaluation_scores s
                JOIN ai_responses r ON r.id = s.response_id
                WHERE s.run_id = ? AND r.success = 1 AND s.final_score IS NOT NULL
                """,
                (run_id,),
            ).fetchone()
            new_avg = round(float(avg_row["avg_s"]), 4) if avg_row and avg_row["avg_s"] is not None else None
            conn.execute(
                "UPDATE evaluation_runs SET avg_score = ? WHERE id = ?",
                (new_avg, run_id),
            )

    def log_error(
        self,
        *,
        run_id: int | None,
        provider: str,
        model_id: str,
        question_id: str,
        error_type: str,
        message: str,
    ) -> None:
        with self._conn() as conn:
            conn.execute(
                """
                INSERT INTO error_logs (run_id, provider, model_id, question_id, error_type, message, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (run_id, provider, model_id, question_id, error_type, message[:1000], _utc_now()),
            )

    # ------------------------------------------------------------------
    # Analytics, History & Comparison
    # ------------------------------------------------------------------
    def get_dashboard_metrics(self, include_mock: bool = True) -> dict[str, Any]:
        """Compute real KPI metrics directly from SQLite. Never returns fake numbers."""
        where = "" if include_mock else "WHERE is_mock = 0"
        resp_where = "" if include_mock else "WHERE r.is_mock = 0"
        with self._conn() as conn:
            run_row = conn.execute(
                f"""
                SELECT COUNT(*) AS total_runs,
                       COALESCE(SUM(completed_requests), 0) AS successes,
                       COALESCE(SUM(failed_requests), 0) AS failures
                FROM evaluation_runs
                {where}
                """
            ).fetchone()

            detail_row = conn.execute(
                f"""
                SELECT COUNT(DISTINCT r.question_id) AS questions_tested,
                       AVG(CASE WHEN r.success = 1 THEN r.latency_ms END) AS avg_latency_ms,
                       AVG(CASE WHEN r.success = 1 THEN s.final_score END) AS avg_score
                FROM ai_responses r
                LEFT JOIN evaluation_scores s ON s.response_id = r.id
                {resp_where}
                """
            ).fetchone()

            return {
                "total_runs": int(run_row["total_runs"] or 0),
                "questions_tested": int(detail_row["questions_tested"] or 0),
                "avg_score": round(float(detail_row["avg_score"]), 4)
                if detail_row["avg_score"] is not None
                else None,
                "avg_latency_ms": round(float(detail_row["avg_latency_ms"]), 1)
                if detail_row["avg_latency_ms"] is not None
                else None,
                "successful_requests": int(run_row["successes"] or 0),
                "failed_requests": int(run_row["failures"] or 0),
            }

    def list_runs(self, include_mock: bool = True) -> list[dict[str, Any]]:
        where = "" if include_mock else "WHERE is_mock = 0"
        with self._conn() as conn:
            rows = conn.execute(
                f"SELECT * FROM evaluation_runs {where} ORDER BY id DESC"
            ).fetchall()
            return [dict(r) for r in rows]

    def get_run_results(self, run_ids: list[int] | None = None, include_mock: bool = True) -> list[dict[str, Any]]:
        clauses: list[str] = []
        params: list[Any] = []
        if run_ids:
            placeholders = ",".join("?" for _ in run_ids)
            clauses.append(f"r.run_id IN ({placeholders})")
            params.extend(int(i) for i in run_ids)
        if not include_mock:
            clauses.append("r.is_mock = 0")

        where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        sql = f"""
            SELECT
                r.id AS response_id,
                r.run_id,
                run.run_name,
                run.dataset_name,
                run.started_at AS run_started_at,
                r.provider,
                r.model_id,
                r.question_id,
                r.category,
                r.prompt,
                r.expected_answer,
                r.response_text,
                r.latency_ms,
                r.prompt_tokens,
                r.completion_tokens,
                r.total_tokens,
                r.success,
                r.is_mock,
                r.error_type,
                r.error_message,
                s.evaluation_method,
                s.is_heuristic,
                s.exact_match_score,
                s.numeric_score,
                s.keyword_score,
                s.similarity_score,
                s.precision_score,
                s.recall_score,
                s.f1_score,
                s.auto_score,
                s.manual_score,
                s.manual_notes,
                s.final_score,
                s.verification_status,
                s.evidence_json,
                s.review_updated_at,
                s.review_revision,
                s.details_json,
                s.evaluator_version
            FROM ai_responses r
            JOIN evaluation_runs run ON run.id = r.run_id
            LEFT JOIN evaluation_scores s ON s.response_id = r.id
            {where_sql}
            ORDER BY r.run_id DESC, r.id ASC
        """
        with self._conn() as conn:
            rows = conn.execute(sql, params).fetchall()
            return [dict(r) for r in rows]

    def get_leaderboard(self, include_mock: bool = True) -> list[dict[str, Any]]:
        where = "" if include_mock else "WHERE r.is_mock = 0"
        with self._conn() as conn:
            rows = conn.execute(
                f"""
                SELECT
                    r.provider,
                    r.model_id,
                    MAX(r.is_mock) AS is_mock,
                    COUNT(*) AS total_requests,
                    SUM(r.success) AS successful_requests,
                    SUM(CASE WHEN r.success = 0 THEN 1 ELSE 0 END) AS failed_requests,
                    AVG(CASE WHEN r.success = 1 THEN s.final_score END) AS avg_score,
                    AVG(CASE WHEN r.success = 1 THEN r.latency_ms END) AS avg_latency_ms,
                    SUM(COALESCE(r.total_tokens, 0)) AS total_tokens,
                    AVG(CASE WHEN r.success = 1 THEN s.precision_score END) AS avg_precision,
                    AVG(CASE WHEN r.success = 1 THEN s.recall_score END) AS avg_recall,
                    AVG(CASE WHEN r.success = 1 THEN s.f1_score END) AS avg_f1
                FROM ai_responses r
                LEFT JOIN evaluation_scores s ON s.response_id = r.id
                {where}
                GROUP BY r.provider, r.model_id
                ORDER BY COALESCE(AVG(CASE WHEN r.success = 1 THEN s.final_score END), -1) DESC,
                         COALESCE(AVG(CASE WHEN r.success = 1 THEN r.latency_ms END), 999999) ASC
                """
            ).fetchall()
            return [dict(r) for r in rows]

    def list_errors(self, run_id: int | None = None, provider: str | None = None) -> list[dict[str, Any]]:
        clauses: list[str] = []
        params: list[Any] = []
        if run_id is not None:
            clauses.append("run_id = ?")
            params.append(int(run_id))
        if provider:
            clauses.append("provider = ?")
            params.append(provider.strip().lower())
        where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        with self._conn() as conn:
            rows = conn.execute(
                f"SELECT * FROM error_logs {where_sql} ORDER BY id DESC LIMIT 500",
                params,
            ).fetchall()
            return [dict(r) for r in rows]

    def delete_run(self, run_id: int) -> None:
        with self._conn() as conn:
            conn.execute("DELETE FROM evaluation_runs WHERE id = ?", (int(run_id),))

    def clear_error_logs(self) -> None:
        with self._conn() as conn:
            conn.execute("DELETE FROM error_logs")

    # ------------------------------------------------------------------
    # Online Backup, Restore & Integrity Helpers
    # ------------------------------------------------------------------
    def check_integrity(self) -> dict[str, Any]:
        """Run SQLite integrity, foreign-key, and schema version checks."""
        with self._conn() as conn:
            integrity = conn.execute("PRAGMA integrity_check;").fetchone()[0]
            fk_issues = [dict(r) for r in conn.execute("PRAGMA foreign_key_check;").fetchall()]
            user_ver = int(conn.execute("PRAGMA user_version;").fetchone()[0])
        return {
            "ok": integrity == "ok" and len(fk_issues) == 0,
            "integrity": integrity,
            "foreign_key_issues": fk_issues,
            "schema_version": user_ver,
            "size_bytes": self.db_path.stat().st_size if self.db_path.exists() else 0,
        }

    def backup_database(self, destination: Path) -> Path:
        """Create an atomic online backup using SQLite's backup API."""
        dest = Path(destination)
        dest.parent.mkdir(parents=True, exist_ok=True)
        src = sqlite3.connect(str(self.db_path), timeout=15.0)
        dst = sqlite3.connect(str(dest), timeout=15.0)
        try:
            src.backup(dst)
        finally:
            dst.close()
            src.close()
        return dest

    def restore_database(self, backup_file: Path) -> None:
        """Validate a backup SQLite file before restoring it atomically."""
        src_path = Path(backup_file)
        if not src_path.exists():
            raise FileNotFoundError(f"Backup file not found: {src_path}")
        size_bytes = src_path.stat().st_size
        if size_bytes <= 0:
            raise ValueError("Backup file is empty.")
        if size_bytes > 50 * 1024 * 1024:
            raise ValueError("Backup file exceeds the 50 MB safety limit.")

        # Validate integrity and required tables before touching the live DB
        src = sqlite3.connect(str(src_path), timeout=15.0)
        try:
            integrity = src.execute("PRAGMA integrity_check;").fetchone()[0]
            if integrity != "ok":
                raise ValueError(f"Backup integrity check failed: {integrity}")
            tables = {
                r[0]
                for r in src.execute(
                    "SELECT name FROM sqlite_master WHERE type='table'"
                ).fetchall()
            }
            missing = [t for t in REQUIRED_TABLES if t not in tables]
            if missing:
                raise ValueError(f"Backup is missing required table(s): {', '.join(missing)}")

            dst = sqlite3.connect(str(self.db_path), timeout=15.0)
            try:
                src.backup(dst)
            finally:
                dst.close()
        finally:
            src.close()
        clear_init_cache(self.db_path)
        init_database(self.db_path, force=True)

    # ------------------------------------------------------------------
    # Export & Colab Import
    # ------------------------------------------------------------------
    def export_run_csv(self, run_ids: list[int] | None = None) -> bytes:
        rows = self.get_run_results(run_ids=run_ids, include_mock=True)
        buf = io.StringIO()
        if not rows:
            buf.write("run_id,run_name,provider,model_id,question_id,category,final_score,latency_ms,is_mock\n")
            return buf.getvalue().encode("utf-8")

        fields = [
            "run_id",
            "run_name",
            "dataset_name",
            "provider",
            "model_id",
            "is_mock",
            "question_id",
            "category",
            "evaluation_method",
            "is_heuristic",
            "prompt",
            "expected_answer",
            "response_text",
            "exact_match_score",
            "numeric_score",
            "keyword_score",
            "similarity_score",
            "precision_score",
            "recall_score",
            "f1_score",
            "auto_score",
            "manual_score",
            "final_score",
            "manual_notes",
            "latency_ms",
            "prompt_tokens",
            "completion_tokens",
            "total_tokens",
            "success",
            "error_type",
            "error_message",
            "evaluator_version",
        ]
        from datasets.manager import sanitize_csv_cell

        writer = csv.DictWriter(buf, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        for r in rows:
            writer.writerow({k: sanitize_csv_cell(r.get(k, "")) for k in fields})
        return buf.getvalue().encode("utf-8")

    def export_run_json(self, run_ids: list[int] | None = None) -> bytes:
        runs = self.list_runs(include_mock=True)
        if run_ids:
            allowed = set(int(i) for i in run_ids)
            runs = [r for r in runs if r["id"] in allowed]
        rows = self.get_run_results(run_ids=run_ids, include_mock=True)
        payload = {
            "exported_at": _utc_now(),
            "evaluator_version": EVALUATOR_VERSION,
            "run_count": len(runs),
            "runs": runs,
            "responses": rows,
        }
        return json.dumps(payload, indent=2, ensure_ascii=False).encode("utf-8")

    def _compute_colab_fingerprint(
        self,
        *,
        run_name: str,
        dataset_name: str,
        responses: list[dict[str, Any]],
        export_id: str | None = None,
    ) -> str:
        """Compute a deterministic fingerprint to block accidental duplicate Colab imports.

        Normalizes numeric strings and empty fields so CSV and JSON exports of the
        same evaluation rows produce identical content fingerprints even when CSV
        files omit `export_id`.
        """
        if export_id:
            canonical = f"export_id:{export_id.strip()}"
        else:
            def _norm_num(val: Any) -> str:
                if val in (None, ""):
                    return ""
                try:
                    return f"{float(val):.4f}"
                except (TypeError, ValueError):
                    return str(val).strip()

            slim = sorted(
                (
                    str(r.get("provider") or "").strip().lower(),
                    str(r.get("model_id") or "").strip(),
                    str(r.get("question_id") or "").strip(),
                    str(r.get("response_text") or "").strip()[:200],
                    _norm_num(r.get("latency_ms")),
                    _norm_num(r.get("final_score")),
                )
                for r in responses
            )
            canonical = json.dumps({"rows": slim}, sort_keys=True, ensure_ascii=False)
        return hashlib.sha256(canonical.encode("utf-8")).hexdigest()[:32]

    def import_colab_run(self, payload: dict[str, Any]) -> int:
        """Import results exported from the standalone Google Colab notebook.

        Rejects duplicate imports using `export_id` or response fingerprint while
        preserving all existing SQLite records.
        """
        responses = payload.get("responses") or []
        if not isinstance(responses, list) or not responses:
            raise ValueError("Imported Colab file contains no evaluation responses.")

        run_name = str(payload.get("run_name") or f"Colab Import ({_utc_now()})")
        is_mock = bool(payload.get("is_mock", False)) or any(
            str(r.get("is_mock", "")).lower() in {"1", "true", "yes"} or str(r.get("provider", "")).lower() == "mock"
            for r in responses
        )
        dataset_name = str(payload.get("dataset_name") or "Colab Imported Dataset")
        export_id = str(payload.get("export_id")).strip() if payload.get("export_id") else None
        fingerprint = self._compute_colab_fingerprint(
            run_name=run_name,
            dataset_name=dataset_name,
            responses=responses,
            export_id=export_id,
        )

        # Check existing runs for identical import fingerprint
        for existing in self.list_runs(include_mock=True):
            try:
                meta = json.loads(existing.get("settings_json") or "{}")
            except (TypeError, ValueError):
                meta = {}
            if meta.get("import_fingerprint") == fingerprint:
                raise ValueError(
                    f"Duplicate Colab export rejected: already imported as Run #{existing['id']} "
                    f"('{existing['run_name']}')."
                )

        run_id = self.create_run(
            run_name=run_name,
            dataset_id=None,
            dataset_name=dataset_name,
            is_mock=is_mock,
            evaluator_version=str(payload.get("evaluator_version") or EVALUATOR_VERSION),
            settings={
                "source": "google_colab_import",
                "import_fingerprint": fingerprint,
                "export_id": export_id,
                "model_settings": payload.get("settings") or {},
            },
            weights=payload.get("weights") or {},
            total_questions=len({str(r.get("question_id", "")) for r in responses}),
        )

        completed = 0
        failed = 0
        scores: list[float] = []
        latencies: list[float] = []

        for item in responses:
            provider = str(item.get("provider") or "unknown").lower()
            model_id = str(item.get("model_id") or "unknown-model")
            item_mock = (
                str(item.get("is_mock", "")).lower() in {"1", "true", "yes"}
                or provider == "mock"
            )
            model_db_id = self.upsert_model(
                provider=provider,
                model_id=model_id,
                display_name=f"{provider.title()}: {model_id}",
                is_free_tier=True,
                is_mock=item_mock,
            )

            success_raw = item.get("success", True)
            success = str(success_raw).lower() not in {"0", "false", "no"}
            latency_val = item.get("latency_ms")
            try:
                latency_ms = float(latency_val) if latency_val not in (None, "") else 0.0
            except (TypeError, ValueError):
                latency_ms = 0.0

            def _opt_int(val: Any) -> int | None:
                try:
                    return int(val) if val not in (None, "") else None
                except (TypeError, ValueError):
                    return None

            resp_obj = ProviderResponse(
                provider=provider,
                model_id=model_id,
                text=str(item.get("response_text") or ""),
                latency_ms=latency_ms,
                prompt_tokens=_opt_int(item.get("prompt_tokens")),
                completion_tokens=_opt_int(item.get("completion_tokens")),
                total_tokens=_opt_int(item.get("total_tokens")),
                success=success,
                is_mock=item_mock,
                error_message=str(item.get("error_message")) if item.get("error_message") else None,
            )

            question = {
                "question_id": str(item.get("question_id") or "IMPORTED"),
                "category": str(item.get("category") or "General knowledge"),
                "prompt": str(item.get("prompt") or ""),
                "expected_answer": str(item.get("expected_answer") or ""),
                "evaluation_method": str(item.get("evaluation_method") or "similarity"),
            }

            if item.get("final_score") not in (None, ""):
                from evaluation.scorers import ScoreResult

                f_score = float(item["final_score"])
                score_res = ScoreResult(
                    evaluation_method=question["evaluation_method"],
                    is_heuristic=question["evaluation_method"] in {"keyword", "similarity"},
                    auto_score=f_score,
                    final_score=f_score,
                    evaluator_version=str(item.get("evaluator_version") or EVALUATOR_VERSION),
                    details={"imported_from": "google_colab"},
                )
            else:
                from evaluation.scorers import score_response

                score_res = score_response(
                    question["expected_answer"],
                    resp_obj.text,
                    question["evaluation_method"],
                    request_success=success,
                )

            self.save_response_and_score(
                run_id=run_id,
                model_db_id=model_db_id,
                question=question,
                response=resp_obj,
                score=score_res,
            )
            if success:
                completed += 1
                latencies.append(latency_ms)
                if score_res.final_score is not None:
                    scores.append(score_res.final_score)
            else:
                failed += 1

        self.finalize_run(
            run_id=run_id,
            status="completed" if failed == 0 else ("partial_quota" if completed > 0 else "failed"),
            completed_requests=completed,
            failed_requests=failed,
            avg_score=round(sum(scores) / len(scores), 4) if scores else None,
            avg_latency_ms=round(sum(latencies) / len(latencies), 1) if latencies else None,
        )
        return run_id
