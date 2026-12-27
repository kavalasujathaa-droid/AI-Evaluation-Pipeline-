"""Deterministic Intelligent Model Recommendation Engine (Phase 08 Fair Ranking).

Guarantees:
- Uses ONLY unified canonical statuses (normalizes aliases via `normalize_status_label`).
- Multi-model verified accuracy rankings are calculated strictly on the
  COMMON independently verified questions across compared models (fair apples-to-apples).
- Clearly separates `weighted_ranking_score` (0-100 priority index) from `verified_accuracy` (%).
- NEVER treats missing correctness data as 0% accuracy.
- Displays denominators, verification coverage, and ties honestly.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import pandas as pd

from ui.charts import normalize_status_label

PRIORITY_PRESETS: dict[str, dict[str, float]] = {
    "Balanced": {"accuracy": 0.50, "speed": 0.25, "reliability": 0.25},
    "Accuracy first": {"accuracy": 0.75, "speed": 0.10, "reliability": 0.15},
    "Speed first": {"accuracy": 0.25, "speed": 0.60, "reliability": 0.15},
    "Reliability first": {"accuracy": 0.25, "speed": 0.15, "reliability": 0.60},
    "Local and private": {"accuracy": 0.50, "speed": 0.25, "reliability": 0.25},
}

MIN_COVERAGE_FOR_WINNER = 0.25


@dataclass
class ModelStat:
    model_id: str
    provider: str
    is_local: bool
    questions_compared: int
    verified_correct: int
    verified_incorrect: int
    verified_total: int
    common_verified_correct: int
    common_verified_total: int
    verification_coverage: float
    verified_accuracy: float | None
    common_verified_accuracy: float | None
    completed_requests: int
    attempted_requests: int
    completion_rate: float
    avg_latency_ms: float | None
    weighted_score: float | None = None


@dataclass
class RecommendationReport:
    priority: str
    weights: dict[str, float]
    normalization_method: str
    ranking_formula: str
    has_reliable_winner: bool
    winner_label: str
    winner_ranking_score: float | None
    summary_explanation: str
    common_verified_qids: list[str] = field(default_factory=list)
    model_stats: list[ModelStat] = field(default_factory=list)
    highest_accuracy_label: str = "Insufficient verified data"
    fastest_label: str = "Unavailable"
    most_reliable_label: str = "Unavailable"
    best_local_label: str = "No local model evaluated"
    best_by_category: dict[str, str] = field(default_factory=dict)
    limitations: list[str] = field(default_factory=list)


def _format_ties(pairs: list[tuple[str, float]], *, fmt: str = "{:.1f}%") -> str:
    if not pairs:
        return "Unavailable"
    best_val = max(v for _, v in pairs)
    winners = [m for m, v in pairs if abs(v - best_val) < 1e-6]
    val_str = fmt.format(best_val)
    if len(winners) > 1:
        return f"Tie: {', '.join(winners)} ({val_str})"
    return f"{winners[0]} ({val_str})"


def compute_model_recommendations(
    df: pd.DataFrame,
    *,
    priority: str = "Balanced",
    custom_weights: dict[str, float] | None = None,
    status_col: str = "ver_status",
) -> RecommendationReport:
    """Compute fair, deterministic model recommendations using common verified questions."""
    base_weights = custom_weights if custom_weights else PRIORITY_PRESETS.get(priority, PRIORITY_PRESETS["Balanced"])
    w_sum = sum(max(0.0, float(v)) for v in base_weights.values()) or 1.0
    weights = {
        "accuracy": round(max(0.0, float(base_weights.get("accuracy", 0.5))) / w_sum, 4),
        "speed": round(max(0.0, float(base_weights.get("speed", 0.25))) / w_sum, 4),
        "reliability": round(max(0.0, float(base_weights.get("reliability", 0.25))) / w_sum, 4),
    }

    norm_desc = (
        "Verified accuracy & completion rate: ratios in [0, 1]. "
        "Speed score: fastest_avg_ms / model_avg_ms in (0, 1]. "
        "Weighted ranking score is a priority index (0-100), NOT overall model accuracy."
    )
    formula_desc = (
        f"ranking_score = 100 * ({weights['accuracy']:.2f} * common_verified_accuracy "
        f"+ {weights['speed']:.2f} * speed_norm "
        f"+ {weights['reliability']:.2f} * completion_rate)"
    )

    if df.empty:
        return RecommendationReport(
            priority=priority,
            weights=weights,
            normalization_method=norm_desc,
            ranking_formula=formula_desc,
            has_reliable_winner=False,
            winner_label="No reliable winner yet",
            winner_ranking_score=None,
            summary_explanation="No evaluation records are selected.",
            limitations=["Empty selection."],
        )

    work = df.copy()
    raw_col = status_col if status_col in work.columns else "verification_status"
    work["_st"] = work[raw_col].apply(normalize_status_label) if raw_col in work.columns else "Unverified"
    if "provider" not in work.columns:
        work["provider"] = "unknown"

    models_all = sorted(work["model_id"].dropna().unique().tolist())
    # Identify COMMON independently verified questions across all compared models
    ver_sets = []
    for m in models_all:
        msub = work[(work["model_id"] == m) & (work["_st"].isin(["Verified Correct", "Verified Incorrect"]))]
        ver_sets.append(set(msub["question_id"].tolist()))
    common_ver_qids = sorted(set.intersection(*ver_sets)) if ver_sets else []

    stats: list[ModelStat] = []
    for mid in models_all:
        grp = work[work["model_id"] == mid]
        st_s = grp["_st"]
        v_ok = int((st_s == "Verified Correct").sum())
        v_bad = int((st_s == "Verified Incorrect").sum())
        v_tot = v_ok + v_bad

        c_grp = grp[grp["question_id"].isin(common_ver_qids) & grp["_st"].isin(["Verified Correct", "Verified Incorrect"])]
        c_ok = int((c_grp["_st"] == "Verified Correct").sum())
        c_tot = len(c_grp)

        attempted = len(grp)
        completed = int((grp["success"] == 1).sum())
        cov = v_tot / max(1, attempted)
        acc = (v_ok / v_tot) if v_tot > 0 else None
        c_acc = (c_ok / c_tot) if c_tot > 0 else None
        lat_s = grp[(grp["success"] == 1) & grp["latency_ms"].notna()]["latency_ms"]
        avg_ms = float(lat_s.mean()) if not lat_s.empty else None
        prov = str(grp["provider"].iloc[0] or "unknown").lower()
        stats.append(
            ModelStat(
                model_id=str(mid),
                provider=prov,
                is_local=(prov == "ollama"),
                questions_compared=int(grp["question_id"].nunique()),
                verified_correct=v_ok,
                verified_incorrect=v_bad,
                verified_total=v_tot,
                common_verified_correct=c_ok,
                common_verified_total=c_tot,
                verification_coverage=round(cov, 4),
                verified_accuracy=round(acc, 4) if acc is not None else None,
                common_verified_accuracy=round(c_acc, 4) if c_acc is not None else None,
                completed_requests=completed,
                attempted_requests=attempted,
                completion_rate=round(completed / max(1, attempted), 4),
                avg_latency_ms=round(avg_ms, 1) if avg_ms is not None else None,
            )
        )

    limitations: list[str] = []
    max_q = max(s.questions_compared for s in stats)
    if max_q < 5:
        limitations.append(f"Small sample ({max_q} question(s)); do not conclude a model is universally better.")
    if len(models_all) >= 2 and not common_ver_qids:
        limitations.append("Models have zero common independently verified questions; falling back to individual verified counts only where available.")

    pool = [s for s in stats if s.is_local] if priority == "Local and private" else stats
    if priority == "Local and private" and not pool:
        return RecommendationReport(
            priority=priority,
            weights=weights,
            normalization_method=norm_desc,
            ranking_formula=formula_desc,
            has_reliable_winner=False,
            winner_label="No local model evaluated",
            winner_ranking_score=None,
            summary_explanation="Priority is 'Local execution preferred', but no local Ollama model appears in this evaluation.",
            common_verified_qids=common_ver_qids,
            model_stats=stats,
            limitations=limitations,
        )

    # Category highlights (verified only)
    best_by_cat: dict[str, str] = {}
    ver_df = work[work["_st"].isin(["Verified Correct", "Verified Incorrect"])]
    if not ver_df.empty and "category" in ver_df.columns:
        for cat, cgrp in ver_df.groupby("category"):
            pairs = []
            for mid, mgrp in cgrp.groupby("model_id"):
                ok_c = int((mgrp["_st"] == "Verified Correct").sum())
                pairs.append((str(mid), 100.0 * ok_c / len(mgrp)))
            best_by_cat[str(cat)] = _format_ties(pairs)

    # Accuracy highlight uses common verified questions when >= 2 models share them!
    use_common = len(models_all) >= 2 and len(common_ver_qids) >= 1
    acc_pairs = [
        (s.model_id, (s.common_verified_accuracy if use_common else s.verified_accuracy) * 100.0)
        for s in stats
        if (s.common_verified_accuracy if use_common else s.verified_accuracy) is not None
        and s.verification_coverage >= MIN_COVERAGE_FOR_WINNER
    ]
    highest_acc = _format_ties(acc_pairs) if acc_pairs else "Insufficient verified data"

    lat_valid = [s for s in stats if s.avg_latency_ms is not None and s.avg_latency_ms > 0]
    if lat_valid:
        min_ms = min(s.avg_latency_ms for s in lat_valid if s.avg_latency_ms is not None)
        fast_winners = [s.model_id for s in lat_valid if s.avg_latency_ms is not None and abs(s.avg_latency_ms - min_ms) < 5.0]
        fastest_lbl = (f"Tie: {', '.join(fast_winners)}" if len(fast_winners) > 1 else fast_winners[0]) + f" ({min_ms / 1000:.2f} s)"
    else:
        fastest_lbl = "Unavailable"

    most_reliable = _format_ties([(s.model_id, s.completion_rate * 100.0) for s in stats])

    local_cands = [s for s in stats if s.is_local]
    if local_cands:
        local_acc = [(s.model_id, s.verified_accuracy * 100.0) for s in local_cands if s.verified_accuracy is not None]
        best_local = _format_ties(local_acc) if local_acc else _format_ties([(s.model_id, s.completion_rate * 100.0) for s in local_cands], fmt="{:.0f}% completed")
    else:
        best_local = "No local model evaluated"

    eligible = [
        s for s in pool
        if (s.common_verified_accuracy if (use_common and s.common_verified_total > 0) else s.verified_accuracy) is not None
        and s.verification_coverage >= MIN_COVERAGE_FOR_WINNER
    ]
    if not eligible:
        limitations.append("Insufficient independently verified responses (need >= 25% coverage per model).")
        return RecommendationReport(
            priority=priority,
            weights=weights,
            normalization_method=norm_desc,
            ranking_formula=formula_desc,
            has_reliable_winner=False,
            winner_label="No reliable winner can be determined",
            winner_ranking_score=None,
            summary_explanation=(
                "No reliable overall winner can be determined because verification coverage is insufficient. "
                "Missing correctness data is never treated as 0% accuracy."
            ),
            common_verified_qids=common_ver_qids,
            model_stats=stats,
            highest_accuracy_label=highest_acc,
            fastest_label=fastest_lbl,
            most_reliable_label=most_reliable,
            best_local_label=best_local,
            best_by_category=best_by_cat,
            limitations=limitations,
        )

    fastest_elig_ms = min((s.avg_latency_ms for s in eligible if s.avg_latency_ms and s.avg_latency_ms > 0), default=None)
    for s in eligible:
        acc_val = s.common_verified_accuracy if (use_common and s.common_verified_accuracy is not None) else s.verified_accuracy
        sp_norm = (fastest_elig_ms / s.avg_latency_ms) if (fastest_elig_ms and s.avg_latency_ms and s.avg_latency_ms > 0) else 0.0
        s.weighted_score = round(
            100.0 * (
                weights["accuracy"] * float(acc_val)
                + weights["speed"] * sp_norm
                + weights["reliability"] * s.completion_rate
            ),
            1,
        )

    best_score = max(float(s.weighted_score) for s in eligible if s.weighted_score is not None)
    winners = [s for s in eligible if s.weighted_score is not None and abs(s.weighted_score - best_score) < 0.05]

    basis_note = f"on {len(common_ver_qids)} common verified question(s)" if use_common else "on available verified questions"
    if len(winners) > 1:
        w_names = ", ".join(w.model_id for w in winners)
        winner_lbl = f"Tie: {w_names}"
        explanation = (
            f"{w_names} tied with a weighted ranking score of {best_score:.1f}/100 ({priority}) {basis_note}. "
            "Note: the weighted ranking score is a priority index, not overall model accuracy."
        )
    else:
        w = winners[0]
        acc_show_ok = w.common_verified_correct if use_common else w.verified_correct
        acc_show_tot = w.common_verified_total if use_common else w.verified_total
        acc_show_pct = (100.0 * acc_show_ok / acc_show_tot) if acc_show_tot else 0.0
        winner_lbl = w.model_id
        explanation = (
            f"{w.model_id} leads {basis_note} with weighted ranking score {best_score:.1f}/100 "
            f"(priority index, NOT overall accuracy): {acc_show_ok}/{acc_show_tot} verified correct "
            f"({acc_show_pct:.0f}% verified accuracy, {w.verification_coverage * 100:.0f}% coverage), "
            f"{w.completion_rate * 100:.0f}% completed"
            + (f", {w.avg_latency_ms / 1000:.2f} s avg response time." if w.avg_latency_ms else ".")
        )

    return RecommendationReport(
        priority=priority,
        weights=weights,
        normalization_method=norm_desc,
        ranking_formula=formula_desc,
        has_reliable_winner=True,
        winner_label=winner_lbl,
        winner_ranking_score=best_score,
        summary_explanation=explanation,
        common_verified_qids=common_ver_qids,
        model_stats=stats,
        highest_accuracy_label=highest_acc,
        fastest_label=fastest_lbl,
        most_reliable_label=most_reliable,
        best_local_label=best_local,
        best_by_category=best_by_cat,
        limitations=limitations,
    )
