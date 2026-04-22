"""Monthly trends section renderer."""

from __future__ import annotations

import pandas as pd
import plotly.express as px
import streamlit as st

from components import render_section_title, render_source_badges


def render_monthly_trends(monthly_payload: dict) -> None:
    """Render chart of monthly listens from backend analytics endpoint."""

    render_section_title(
        "Monthly Trends",
        "Listen volume grouped by month, useful for spotting streaks and quiet periods.",
        badge_text="Listening history from Last.fm",
    )
    render_source_badges(["Source: /analytics/monthly-listens", "Aggregation: by month"])

    items = monthly_payload.get("items", []) if isinstance(monthly_payload, dict) else []
    if not items:
        st.info("No monthly trend data yet.")
        return

    df = pd.DataFrame(items)
    df["month_start"] = pd.to_datetime(df["month_start"])
    df = df.sort_values("month_start")

    fig = px.line(
        df,
        x="month_start",
        y="play_count",
        markers=True,
        template="plotly_dark",
        title="Listening Events by Month",
    )
    fig.update_layout(
        xaxis_title="Month",
        yaxis_title="Plays",
        margin=dict(l=10, r=10, t=44, b=10),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
    )
    fig.update_traces(line_color="#ff8a3d", marker_color="#ff8a3d")
    st.plotly_chart(fig, use_container_width=True)

