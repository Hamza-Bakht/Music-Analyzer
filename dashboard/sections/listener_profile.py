"""Listener profile section renderer."""

from __future__ import annotations

import plotly.graph_objects as go
import streamlit as st

from components import render_section_title, render_source_badges


def _gauge(metric_name: str, value: float) -> go.Figure:
    fig = go.Figure(
        go.Indicator(
            mode="gauge+number",
            value=value,
            number={"suffix": "", "font": {"color": "#e6ecff"}},
            title={"text": metric_name.replace("_", " ").title()},
            gauge={
                "axis": {"range": [0, 100]},
                "bar": {"color": "#ff8a3d"},
                "bgcolor": "rgba(255,255,255,0.08)",
                "steps": [
                    {"range": [0, 33], "color": "rgba(255,255,255,0.04)"},
                    {"range": [33, 66], "color": "rgba(255,255,255,0.08)"},
                    {"range": [66, 100], "color": "rgba(255,255,255,0.12)"},
                ],
            },
        )
    )
    fig.update_layout(
        template="plotly_dark",
        margin=dict(l=10, r=10, t=36, b=10),
        paper_bgcolor="rgba(0,0,0,0)",
    )
    return fig


def render_listener_profile(profile_payload: dict) -> None:
    """Render profile metrics and backend-provided explanations."""

    render_section_title(
        "Listener Profile",
        "Heuristic profile metrics computed from listening history windows.",
        badge_text="Mixed-source where supported",
    )
    render_source_badges(["Primary source: listening_events", "Method: backend heuristics"])

    if not isinstance(profile_payload, dict):
        st.info("No listener profile data yet.")
        return

    metric_names = [
        "loyalty_score",
        "exploration_score",
        "diversity_score",
        "recent_taste_drift",
    ]
    cols = st.columns(4)
    for col, metric_name in zip(cols, metric_names):
        with col:
            value = float(profile_payload.get(metric_name, 0.0) or 0.0)
            st.plotly_chart(_gauge(metric_name, value), use_container_width=True)

    explanations = profile_payload.get("explanations", [])
    if explanations:
        st.markdown("### Metric Definitions")
        for item in explanations:
            name = item.get("name", "metric")
            definition = item.get("definition", "")
            range_hint = item.get("range_hint", "")
            st.markdown(f"- **`{name}`**: {definition} _({range_hint})_")

