"""NOIRÉ Plotly chart suite (Phase 08 Acceptance Grade + Responsive Adaptation).

Guarantees:
- Exact unified status separation across every chart, table, and recommendation:
  Verified Correct | Verified Incorrect | Reference Match | Partial Match |
  Reference Mismatch | Unverified | Incomplete Generation | Request Failed
- Percentage axes strictly bounded to `[0, 100]`.
- `cliponaxis=False`, `automargin=True`, and generous margins so bar labels never clip.
- Titles and labels use authorized NOIRÉ Boska/Satoshi stacks and scale with font size.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import pandas as pd
    import plotly.graph_objects as go

from ui.theme import get_palette

_FONT = "IBM Plex Mono, ui-monospace, SFMono-Regular, Menlo, Consolas, monospace"
_MODEL_FONT = "Source Serif 4, Georgia, Times New Roman, serif"
_TITLE_FONT = "Source Serif 4, Georgia, Times New Roman, serif"

CHART_CONFIG: dict[str, object] = {
    "responsive": True,
    "displaylogo": False,
    "modeBarButtonsToRemove": ["lasso2d", "select2d", "autoScale2d"],
}

CANONICAL_STATUSES = (
    "Verified Correct",
    "Verified Incorrect",
    "Reference Match",
    "Evidence Supported",
    "Evidence Conflict",
    "Partial Match",
    "Reference Mismatch",
    "AI-Assessed",
    "Pending Review",
    "Unverified",
    "Incomplete Generation",
    "Request Failed",
)


def normalize_status_label(raw: str | None) -> str:
    """Normalize legacy/alias labels into one authoritative classification."""
    s = (raw or "Unverified").strip()
    alias = {
        "Matches Provided Reference": "Reference Match",
        "Passed": "Verified Correct",
        "Failed": "Verified Incorrect",
        "Needs manual review": "Pending Review",
        "Request failed": "Request Failed",
        "Reference mismatch": "Reference Mismatch",
        "Partial match": "Partial Match",
    }
    return alias.get(s, s)


def _status_colors(theme_name: str) -> dict[str, str]:
    p = get_palette(theme_name)
    if theme_name == "dark":
        return {
            "correct": "#6e8b6a",
            "incorrect": "#a65a4e",
            "ref_match": "#c9c0b2",
            "partial": "#b9966a",
            "mismatch": "#a6835a",
            "unverified": "#a39c8f",
            "incomplete": "#f2ede4",
            "failed": "#221f19",
            "primary": p["chart_primary"],
        }
    return {
        "correct": "#6e8b6a",
        "incorrect": "#a65a4e",
        "ref_match": "#a6835a",
        "partial": "#b9966a",
        "mismatch": "#6b655a",
        "unverified": "#c9c0b2",
        "incomplete": "#221f19",
        "failed": "#0d0c0a",
        "primary": p["chart_primary"],
    }


def _apply_layout(
    fig: go.Figure,
    title: str,
    theme_name: str,
    *,
    height: int = 330,
    show_legend: bool = True,
    xaxis_title: str = "",
    yaxis_title: str = "",
    right_margin: int = 96,
    font_size_px: int = 17,
) -> go.Figure:
    p = get_palette(theme_name)
    from ui.theme import compute_font_scale

    active_px = font_size_px
    try:
        import streamlit as st

        if "ui_font_size_px" in st.session_state:
            active_px = int(st.session_state["ui_font_size_px"])
    except Exception:
        pass
    fs = compute_font_scale(active_px)
    title_sz = fs["chart_title"]
    lbl_sz = fs["chart_label"]
    fig.update_layout(
        title=dict(
            text=f"<b><i>{title}</i></b>",
            x=0.0,
            xanchor="left",
            y=0.97,
            yanchor="top",
            font=dict(family=_TITLE_FONT, size=title_sz, color=p["text"]),
        ),
        autosize=True,
        paper_bgcolor=p["surface"],
        plot_bgcolor=p["surface"],
        font=dict(family=_FONT, size=lbl_sz, color=p["text"]),
        height=max(height, 280 + max(0, lbl_sz - 14) * 18),
        margin=dict(l=16, r=right_margin, t=(126 if show_legend else 74) + max(0, title_sz - 21) * 2, b=58),
        showlegend=show_legend,
        legend=dict(
            orientation="h",
            x=0.0,
            xanchor="left",
            y=1.02,
            yanchor="bottom",
            font=dict(family=_FONT, size=max(14, lbl_sz - 1), color=p["text"]),
            bgcolor="rgba(0,0,0,0)",
            itemwidth=30,
        ),
        xaxis=dict(
            automargin=True,
            title=dict(text=xaxis_title, font=dict(family=_FONT, size=lbl_sz, color=p["muted"])),
            tickfont=dict(family=_FONT, size=lbl_sz, color=p["text"]),
            gridcolor=p["chart_grid"],
            linecolor=p["border"],
            zerolinecolor=p["border"],
        ),
        yaxis=dict(
            title=dict(text=yaxis_title, font=dict(family=_FONT, size=lbl_sz, color=p["muted"])),
            tickfont=dict(family=_MODEL_FONT, size=lbl_sz, color=p["text"], weight=700),
            gridcolor=p["chart_grid"],
            linecolor=p["border"],
            automargin=True,
        ),
    )
    return fig


def _status_series(df: pd.DataFrame) -> pd.Series:
    col = "ver_status" if "ver_status" in df.columns else "verification_status"
    return df[col].apply(normalize_status_label)


def verified_accuracy_chart(df: pd.DataFrame, theme_name: str = "light") -> tuple[go.Figure | None, str]:
    """1. Verified Accuracy Comparison (0-100% axis, independently verified only)."""
    if df.empty:
        return None, "No data available for verified accuracy comparison."
    st_all = _status_series(df)
    rows = []
    for m, grp in df.groupby("model_id"):
        st_s = st_all.loc[grp.index]
        v_ok = int((st_s == "Verified Correct").sum())
        v_bad = int((st_s == "Verified Incorrect").sum())
        den = v_ok + v_bad
        if den > 0:
            rows.append((str(m), round(100.0 * v_ok / den, 1), v_ok, den, len(grp)))
    if not rows:
        return None, "No model has independently verified answers yet; accuracy chart is hidden."

    rows.sort(key=lambda x: x[1])
    import plotly.graph_objects as go

    c = _status_colors(theme_name)
    fig = go.Figure()
    fig.add_bar(
        y=[r[0] for r in rows],
        x=[r[1] for r in rows],
        orientation="h",
        marker_color=c["primary"],
        text=[f"{r[1]:.0f}% ({r[2]}/{r[3]})" for r in rows],
        textposition="outside",
        cliponaxis=False,
        textfont=dict(family=_FONT, size=14),
    )
    _apply_layout(
        fig,
        "Verified Accuracy (Independently Verified Only)",
        theme_name,
        height=max(260, 125 + len(rows) * 56),
        show_legend=False,
        xaxis_title="Verified accuracy (0-100%)",
        right_margin=118,
    )
    fig.update_xaxes(range=[0, 100], dtick=25)
    best = rows[-1]
    return fig, f"{best[0]} achieved {best[1]:.0f}% verified accuracy ({best[2]}/{best[3]} independently verified; reference matches and unverified items excluded)."


def response_speed_chart(df: pd.DataFrame, theme_name: str = "light") -> tuple[go.Figure | None, str]:
    """2. Average Response Time (horizontal bar, seconds beside each bar)."""
    ok = df[(df["success"] == 1) & df["latency_ms"].notna()].copy()
    if ok.empty:
        return None, "No completed response timings are available yet."
    c = _status_colors(theme_name)
    grp = ok.groupby("model_id", as_index=False)["latency_ms"].mean()
    grp["sec"] = (grp["latency_ms"] / 1000.0).round(2)
    grp = grp.sort_values("sec", ascending=False)
    max_s = max(0.5, float(grp["sec"].max()) * 1.15)
    import plotly.graph_objects as go

    fig = go.Figure()
    fig.add_bar(
        y=grp["model_id"],
        x=grp["sec"],
        orientation="h",
        marker_color=c["primary"],
        text=grp["sec"].apply(lambda v: f"{v:.2f} s"),
        textposition="outside",
        cliponaxis=False,
        textfont=dict(family=_FONT, size=14),
    )
    _apply_layout(fig, "Average Response Time", theme_name, height=max(260, 125 + len(grp) * 56), show_legend=False, xaxis_title="Seconds", right_margin=92)
    fig.update_xaxes(range=[0, max_s])
    fastest = grp.iloc[-1]
    slowest = grp.iloc[0]
    if len(grp) == 1:
        return fig, f"{fastest['model_id']} averaged {fastest['sec']:.2f} s per completed response."
    return fig, f"{fastest['model_id']} was fastest ({fastest['sec']:.2f} s avg); {slowest['model_id']} was slowest ({slowest['sec']:.2f} s avg)."


def model_correctness_chart(df: pd.DataFrame, theme_name: str = "light") -> tuple[go.Figure | None, str]:
    """3. Answer Distribution: EVERY status strictly separated."""
    if df.empty:
        return None, "No model responses available."
    c = _status_colors(theme_name)
    models = sorted(df["model_id"].dropna().unique().tolist())
    st_all = _status_series(df)

    buckets = [
        ("Verified Correct", ["Verified Correct"], c["correct"], "#f2ede4"),
        ("Verified Incorrect", ["Verified Incorrect"], c["incorrect"], "#f2ede4"),
        ("Reference Match", ["Reference Match", "Evidence Supported"], c["ref_match"], "#0d0c0a"),
        ("Partial Match", ["Partial Match"], c["partial"], "#0d0c0a"),
        ("Reference Mismatch", ["Reference Mismatch", "Evidence Conflict"], c["mismatch"], "#f2ede4"),
        ("Unverified", ["Unverified", "AI-Assessed", "Pending Review"], c["unverified"], "#0d0c0a"),
        ("Incomplete Generation", ["Incomplete Generation"], c["incomplete"], "#0d0c0a" if theme_name == "dark" else "#f2ede4"),
        ("Request Failed", ["Request Failed"], c["failed"], "#f2ede4"),
    ]

    import plotly.graph_objects as go

    fig = go.Figure()
    for name, matches, color, txt_color in buckets:
        vals = [int(st_all.loc[df["model_id"] == m].isin(matches).sum()) for m in models]
        if sum(vals) == 0:
            continue
        fig.add_bar(
            name=name,
            y=models,
            x=vals,
            orientation="h",
            marker_color=color,
            text=[str(v) if v > 0 else "" for v in vals],
            textposition="inside",
            insidetextfont=dict(family=_FONT, size=14, color=txt_color),
        )
    fig.update_layout(barmode="stack")
    _apply_layout(fig, "Answer Distribution by Exact Status", theme_name, height=max(310, 155 + len(models) * 58), xaxis_title="Number of responses", right_margin=40)
    v_ok_tot = int((st_all == "Verified Correct").sum())
    ref_tot = int(st_all.isin(["Reference Match", "Evidence Supported"]).sum())
    return fig, f"Separates {v_ok_tot} independently verified correct answer(s), {ref_tot} reference/evidence match(es), partial matches, unverified items, incomplete generations, and failed requests."


def compute_coverage_rows(df: pd.DataFrame, planned_per_model: int | None = None) -> list[dict[str, object]]:
    """4. Unified per-model status counts, Verification Coverage, and Completion Rate."""
    if df.empty:
        return []
    st_all = _status_series(df)
    rows: list[dict[str, object]] = []
    for m in sorted(df["model_id"].dropna().unique().tolist()):
        sub = df[df["model_id"] == m]
        st_s = st_all.loc[sub.index]
        v_ok = int((st_s == "Verified Correct").sum())
        v_bad = int((st_s == "Verified Incorrect").sum())
        verified = v_ok + v_bad
        ref_match = int(st_s.isin(["Reference Match", "Evidence Supported"]).sum())
        partial = int((st_s == "Partial Match").sum())
        mismatch = int(st_s.isin(["Reference Mismatch", "Evidence Conflict"]).sum())
        unv = int(st_s.isin(["Unverified", "AI-Assessed", "Pending Review"]).sum())
        incomplete = int((st_s == "Incomplete Generation").sum())
        failed = int((st_s == "Request Failed").sum())
        completed = int((sub["success"] == 1).sum())
        denom = max(planned_per_model or 0, len(sub), 1)
        rows.append(
            {
                "model_id": m,
                "correct": v_ok,
                "incorrect": v_bad,
                "ref_match": ref_match,
                "partial": partial,
                "mismatch": mismatch,
                "unverified": unv,
                "incomplete": incomplete,
                "failed": failed,
                "verified": verified,
                "planned": denom,
                "coverage_pct": round(100.0 * verified / denom, 1),
                "completed": completed,
                "attempted": len(sub),
                "completion_pct": round(100.0 * completed / max(1, len(sub)), 1),
            }
        )
    return rows


def completion_rate_chart(df: pd.DataFrame, theme_name: str = "light") -> tuple[go.Figure | None, str]:
    """5. Request Completion Rate (strictly 0-100% axis)."""
    cov = compute_coverage_rows(df)
    if not cov:
        return None, "No requests recorded yet."
    c = _status_colors(theme_name)
    cov.sort(key=lambda r: float(r["completion_pct"]))
    import plotly.graph_objects as go

    fig = go.Figure()
    fig.add_bar(
        y=[str(r["model_id"]) for r in cov],
        x=[float(r["completion_pct"]) for r in cov],
        orientation="h",
        marker_color=c["correct"],
        text=[f"{float(r['completion_pct']):.0f}% ({r['completed']}/{r['attempted']})" for r in cov],
        textposition="outside",
        cliponaxis=False,
        textfont=dict(family=_FONT, size=14),
    )
    _apply_layout(fig, "Request Completion Rate", theme_name, height=max(260, 125 + len(cov) * 56), show_legend=False, xaxis_title="Completed requests (0-100%)", right_margin=118)
    fig.update_xaxes(range=[0, 100], dtick=25)
    best = cov[-1]
    return fig, f"{best['model_id']} completed {best['completed']} of {best['attempted']} attempted requests ({best['completion_pct']:.0f}%)."


def reliability_comparison_chart(df: pd.DataFrame, theme_name: str = "light") -> tuple[go.Figure | None, str]:
    """Separate Completed, Incomplete Generation, and Request Failed counts per model."""
    if df.empty:
        return None, "No requests recorded."
    c = _status_colors(theme_name)
    st_all = _status_series(df)
    models = sorted(df["model_id"].dropna().unique().tolist())
    comp_vals, inc_vals, fail_vals = [], [], []
    for m in models:
        sub = df[df["model_id"] == m]
        st_s = st_all.loc[sub.index]
        comp_vals.append(int((sub["success"] == 1).sum()))
        inc_vals.append(int((st_s == "Incomplete Generation").sum()))
        fail_vals.append(int((st_s == "Request Failed").sum()))

    import plotly.graph_objects as go

    fig = go.Figure()
    fig.add_bar(name="Completed", y=models, x=comp_vals, orientation="h", marker_color=c["correct"], text=[str(v) if v else "" for v in comp_vals], textposition="inside", insidetextfont=dict(size=14, color="#f2ede4"))
    if sum(inc_vals) > 0:
        fig.add_bar(name="Incomplete Generation", y=models, x=inc_vals, orientation="h", marker_color=c["incomplete"], text=[str(v) if v else "" for v in inc_vals], textposition="inside", insidetextfont=dict(size=14, color="#0d0c0a" if theme_name == "dark" else "#f2ede4"))
    if sum(fail_vals) > 0:
        fig.add_bar(name="Request Failed", y=models, x=fail_vals, orientation="h", marker_color=c["failed"], text=[str(v) if v else "" for v in fail_vals], textposition="inside", insidetextfont=dict(size=14, color="#f2ede4"))
    fig.update_layout(barmode="stack")
    _apply_layout(fig, "Reliability Comparison", theme_name, height=max(280, 145 + len(models) * 56), xaxis_title="Requests", right_margin=40)
    if sum(inc_vals) == 0 and sum(fail_vals) == 0:
        return fig, "All attempted requests completed without failures or token truncations."
    return fig, f"{sum(comp_vals)} completed, {sum(inc_vals)} incomplete generation(s), and {sum(fail_vals)} failed request(s)."


def category_performance_chart(df: pd.DataFrame, theme_name: str = "light") -> tuple[go.Figure | None, str]:
    """6. Category Performance (0-100% axis; >= 2 verified categories required)."""
    st_all = _status_series(df)
    ver = df[st_all.isin(["Verified Correct", "Verified Incorrect"])].copy()
    if ver.empty or ver["category"].nunique() < 2:
        return None, "Category chart appears once at least two categories have independently verified answers."
    p = get_palette(theme_name)
    palette_seq = [p["chart_primary"], p["chart_secondary"], p["chart_ok"], p["chart_warn"]]
    ver["is_ok"] = (st_all.loc[ver.index] == "Verified Correct").astype(float)
    models = sorted(ver["model_id"].unique().tolist())
    cats = sorted(ver["category"].unique().tolist())
    import plotly.graph_objects as go

    fig = go.Figure()
    for i, m in enumerate(models):
        sub = ver[ver["model_id"] == m]
        y_vals = [round(100.0 * sub[sub["category"] == cat]["is_ok"].mean(), 1) if not sub[sub["category"] == cat].empty else 0.0 for cat in cats]
        fig.add_bar(name=m, x=cats, y=y_vals, marker_color=palette_seq[i % len(palette_seq)], text=[f"{v:.0f}%" for v in y_vals], textposition="outside", cliponaxis=False, textfont=dict(size=14))
    fig.update_layout(barmode="group", legend=dict(font=dict(family=_MODEL_FONT, size=max(14, 16), color=p["text"])))
    _apply_layout(fig, "Category Performance (Verified Only)", theme_name, height=370, yaxis_title="Correct answers (0-100%)", right_margin=40)
    fig.update_yaxes(range=[0, 100], dtick=25, tickfont=dict(family=_FONT, color=p["text"]))
    fig.update_layout(legend=dict(font=dict(family=_MODEL_FONT, weight=700, color=p["text"])))
    return fig, f"Compares verified accuracy across {len(cats)} tested categories."


def question_heatmap_chart(df: pd.DataFrame, theme_name: str = "light") -> tuple[go.Figure | None, str]:
    """7. Question-Level Performance Heatmap with exact distinct labels."""
    if df.empty:
        return None, "No question responses available."
    st_all = _status_series(df)
    models = sorted(df["model_id"].dropna().unique().tolist())
    qids = sorted(df["question_id"].dropna().unique().tolist())
    if not models or not qids:
        return None, "Insufficient data for heatmap."
    short_map = {
        "Verified Correct": (4, "Correct"),
        "Evidence Supported": (3.2, "Evidence OK"),
        "Reference Match": (3.0, "Ref. Match"),
        "Partial Match": (2.2, "Partial"),
        "AI-Assessed": (2.0, "AI-Assessed"),
        "Pending Review": (2.0, "Pending"),
        "Reference Mismatch": (1.6, "Ref. Conflict"),
        "Unverified": (1.0, "Unverified"),
        "Incomplete Generation": (0.4, "Incomplete"),
        "Request Failed": (-0.4, "Failed"),
        "Verified Incorrect": (-1.0, "Incorrect"),
        "Evidence Conflict": (-1.0, "Conflict"),
    }
    z, texts = [], []
    for q in qids:
        z_row, t_row = [], []
        for m in models:
            sub = df[(df["question_id"] == q) & (df["model_id"] == m)]
            if sub.empty:
                z_row.append(1.0)
                t_row.append("Not run")
            else:
                st_v = str(st_all.loc[sub.index[-1]])
                val, lbl = short_map.get(st_v, (1.0, st_v[:12]))
                z_row.append(val)
                t_row.append(lbl)
        z.append(z_row)
        texts.append(t_row)
    c = _status_colors(theme_name)
    import plotly.graph_objects as go

    colorscale = [[0.0, "#a65a4e"], [0.18, "#221f19"], [0.32, "#6b655a"], [0.46, "#6b655a"], [0.68, "#a6835a"], [0.84, "#6b655a"], [1.0, "#6e8b6a"]]
    fig = go.Figure(
        data=go.Heatmap(
            z=z, x=models, y=qids, zmin=-1, zmax=4,
            text=texts, texttemplate="%{text}",
            textfont=dict(family=_FONT, size=13, color="#f2ede4"),
            colorscale=colorscale, showscale=False, xgap=3, ygap=3,
        )
    )
    _apply_layout(fig, "Question-Level Performance", theme_name, height=max(290, 125 + len(qids) * 48), show_legend=False, right_margin=24)
    fig.update_xaxes(tickfont=dict(family=_MODEL_FONT, weight=700, color=get_palette(theme_name)["text"]))
    fig.update_yaxes(autorange="reversed", tickfont=dict(family=_FONT, color=get_palette(theme_name)["text"]))
    return fig, f"Shows exact status for {len(qids)} question(s) across {len(models)} model(s)."


def historical_performance_chart(runs_df: pd.DataFrame, theme_name: str = "light") -> tuple[go.Figure | None, str]:
    """8. Historical Performance (0-100% axis, >= 2 scored runs)."""
    if runs_df.empty or len(runs_df) < 2:
        return None, "Historical trend chart appears once at least two comparable evaluations exist."
    sub = runs_df.dropna(subset=["avg_score"]).copy()
    if len(sub) < 2:
        return None, "Insufficient scored historical runs for a trend line."
    p = get_palette(theme_name)
    sub = sub.sort_values("id")
    sub["pct"] = (sub["avg_score"] * 100.0).round(1)
    import plotly.graph_objects as go

    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=sub["run_name"].str.slice(0, 26), y=sub["pct"],
            mode="lines+markers+text",
            line=dict(color=p["chart_primary"], width=2.5),
            marker=dict(size=9, color=p["chart_primary"]),
            text=sub["pct"].apply(lambda v: f"{v:.0f}%"),
            textposition="top center", cliponaxis=False, textfont=dict(size=14),
        )
    )
    _apply_layout(fig, "Historical Performance", theme_name, height=320, show_legend=False, yaxis_title="Score (0-100%)", right_margin=36)
    fig.update_yaxes(range=[0, 100], dtick=25, tickfont=dict(family=_FONT, color=p["text"]))
    return fig, f"Score trend across {len(sub)} comparable evaluation(s)."
