"""SQLite schema for AI Evaluation Pipeline (v2, 8 normalized tables, zero secrets)."""

from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

SCHEMA_VERSION = 2
REQUIRED_TABLES = (
    "models",
    "datasets",
    "test_questions",
    "evaluation_runs",
    "ai_responses",
    "evaluation_scores",
    "error_logs",
    "documents",
)

SCHEMA_SQL = """
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS models (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    provider TEXT NOT NULL,
    model_id TEXT NOT NULL,
    display_name TEXT NOT NULL,
    is_free_tier INTEGER NOT NULL DEFAULT 1,
    is_mock INTEGER NOT NULL DEFAULT 0,
    default_temperature REAL NOT NULL DEFAULT 0.0,
    default_max_tokens INTEGER NOT NULL DEFAULT 512,
    notes TEXT DEFAULT '',
    created_at TEXT NOT NULL,
    UNIQUE(provider, model_id)
);

CREATE TABLE IF NOT EXISTS datasets (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE,
    description TEXT DEFAULT '',
    source_type TEXT NOT NULL DEFAULT 'custom',
    question_count INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS test_questions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    dataset_id INTEGER NOT NULL,
    question_id TEXT NOT NULL,
    category TEXT NOT NULL,
    prompt TEXT NOT NULL,
    expected_answer TEXT NOT NULL DEFAULT '',
    evaluation_method TEXT NOT NULL DEFAULT 'auto',
    difficulty TEXT NOT NULL DEFAULT 'Medium',
    metadata_json TEXT NOT NULL DEFAULT '{}',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    UNIQUE(dataset_id, question_id),
    FOREIGN KEY (dataset_id) REFERENCES datasets(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS documents (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    source_type TEXT NOT NULL DEFAULT 'docx',
    content_hash TEXT NOT NULL UNIQUE,
    passages_json TEXT NOT NULL DEFAULT '[]',
    full_text TEXT NOT NULL DEFAULT '',
    passage_count INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS evaluation_runs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    run_name TEXT NOT NULL,
    dataset_id INTEGER,
    dataset_name TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'running',
    is_mock INTEGER NOT NULL DEFAULT 0,
    evaluator_version TEXT NOT NULL,
    settings_json TEXT NOT NULL DEFAULT '{}',
    weights_json TEXT NOT NULL DEFAULT '{}',
    total_questions INTEGER NOT NULL DEFAULT 0,
    completed_requests INTEGER NOT NULL DEFAULT 0,
    failed_requests INTEGER NOT NULL DEFAULT 0,
    avg_score REAL,
    avg_latency_ms REAL,
    started_at TEXT NOT NULL,
    heartbeat_at TEXT,
    finished_at TEXT,
    FOREIGN KEY (dataset_id) REFERENCES datasets(id) ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS ai_responses (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    run_id INTEGER NOT NULL,
    model_db_id INTEGER,
    provider TEXT NOT NULL,
    model_id TEXT NOT NULL,
    question_id TEXT NOT NULL,
    category TEXT NOT NULL,
    prompt TEXT NOT NULL,
    expected_answer TEXT NOT NULL DEFAULT '',
    response_text TEXT NOT NULL DEFAULT '',
    latency_ms REAL,
    prompt_tokens INTEGER,
    completion_tokens INTEGER,
    total_tokens INTEGER,
    success INTEGER NOT NULL DEFAULT 0,
    is_mock INTEGER NOT NULL DEFAULT 0,
    error_type TEXT,
    error_message TEXT,
    created_at TEXT NOT NULL,
    FOREIGN KEY (run_id) REFERENCES evaluation_runs(id) ON DELETE CASCADE,
    FOREIGN KEY (model_db_id) REFERENCES models(id) ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS evaluation_scores (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    response_id INTEGER NOT NULL UNIQUE,
    run_id INTEGER NOT NULL,
    evaluation_method TEXT NOT NULL,
    is_heuristic INTEGER NOT NULL DEFAULT 0,
    exact_match_score REAL,
    numeric_score REAL,
    keyword_score REAL,
    similarity_score REAL,
    precision_score REAL,
    recall_score REAL,
    f1_score REAL,
    auto_score REAL,
    manual_score REAL,
    manual_notes TEXT DEFAULT '',
    final_score REAL,
    verification_status TEXT DEFAULT '',
    evidence_json TEXT NOT NULL DEFAULT '{}',
    review_updated_at TEXT,
    review_revision INTEGER NOT NULL DEFAULT 0,
    details_json TEXT NOT NULL DEFAULT '{}',
    evaluator_version TEXT NOT NULL,
    scored_at TEXT NOT NULL,
    FOREIGN KEY (response_id) REFERENCES ai_responses(id) ON DELETE CASCADE,
    FOREIGN KEY (run_id) REFERENCES evaluation_runs(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS error_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    run_id INTEGER,
    provider TEXT NOT NULL,
    model_id TEXT DEFAULT '',
    question_id TEXT DEFAULT '',
    error_type TEXT NOT NULL,
    message TEXT NOT NULL,
    created_at TEXT NOT NULL,
    FOREIGN KEY (run_id) REFERENCES evaluation_runs(id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_questions_dataset ON test_questions(dataset_id);
CREATE INDEX IF NOT EXISTS idx_runs_mock_id ON evaluation_runs(is_mock, id DESC);
CREATE INDEX IF NOT EXISTS idx_runs_status ON evaluation_runs(status);
CREATE INDEX IF NOT EXISTS idx_responses_run ON ai_responses(run_id);
CREATE INDEX IF NOT EXISTS idx_responses_model ON ai_responses(provider, model_id);
CREATE INDEX IF NOT EXISTS idx_scores_run ON evaluation_scores(run_id);
CREATE INDEX IF NOT EXISTS idx_errors_run ON error_logs(run_id);
"""


def _ensure_column(conn: sqlite3.Connection, table: str, column: str, definition: str) -> None:
    existing = {r[1] for r in conn.execute(f"PRAGMA table_info({table})").fetchall()}
    if column not in existing:
        conn.execute(f"ALTER TABLE {table} ADD COLUMN {column} {definition};")


@contextmanager
def connect(db_path: Path) -> Iterator[sqlite3.Connection]:
    """Open a SQLite connection with FK enforcement, commit/rollback, and guaranteed close."""
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path), timeout=15.0)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    conn.execute("PRAGMA busy_timeout = 15000;")
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


_INITIALIZED_DB_KEYS: set[str] = set()


def clear_init_cache(db_path: Path | None = None) -> None:
    """Forget cached schema initialization (e.g. after database restore or deletion)."""
    if db_path is None:
        _INITIALIZED_DB_KEYS.clear()
    else:
        _INITIALIZED_DB_KEYS.discard(str(Path(db_path).resolve()))


def init_database(db_path: Path, *, force: bool = False) -> None:
    """Create tables/indexes idempotently and run safe additive migrations to v2.

    Skips redundant DDL script execution when this process already initialized
    the same non-empty database file (avoids repeated startup disk writes).
    """
    resolved = str(Path(db_path).resolve())
    if not force and resolved in _INITIALIZED_DB_KEYS:
        try:
            if db_path.exists() and db_path.stat().st_size > 0:
                return
        except OSError:
            pass
    with connect(db_path) as conn:
        if not force and db_path.exists() and db_path.stat().st_size > 0:
            try:
                cur_ver = conn.execute("PRAGMA user_version;").fetchone()[0]
                if cur_ver >= SCHEMA_VERSION:
                    existing_tables = {
                        r[0]
                        for r in conn.execute(
                            "SELECT name FROM sqlite_master WHERE type='table'"
                        ).fetchall()
                    }
                    if all(t in existing_tables for t in REQUIRED_TABLES):
                        _INITIALIZED_DB_KEYS.add(resolved)
                        return
            except sqlite3.Error:
                pass
        conn.executescript(SCHEMA_SQL)
        # Safe additive migrations for pre-existing v1 databases (preserves all rows)
        _ensure_column(conn, "evaluation_runs", "heartbeat_at", "TEXT")
        _ensure_column(conn, "evaluation_scores", "verification_status", "TEXT DEFAULT ''")
        _ensure_column(conn, "evaluation_scores", "evidence_json", "TEXT NOT NULL DEFAULT '{}'")
        _ensure_column(conn, "evaluation_scores", "review_updated_at", "TEXT")
        _ensure_column(conn, "evaluation_scores", "review_revision", "INTEGER NOT NULL DEFAULT 0")
        current_ver = conn.execute("PRAGMA user_version;").fetchone()[0]
        if current_ver < SCHEMA_VERSION:
            conn.execute(f"PRAGMA user_version = {SCHEMA_VERSION};")
    _INITIALIZED_DB_KEYS.add(resolved)
