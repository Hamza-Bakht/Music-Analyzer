"""Overview section renderer."""

from __future__ import annotations

import pandas as pd
import plotly.express as px
import streamlit as st

from components import render_metric_card, render_section_title


def render_overview(overview: dict, monthly_listens: dict) -> None:
    """Render high-level cards and compact monthly trend chart."""

    render_section_title(
        "Overview",
        "Listening history from Last.fm, surfaced through normalized analytics endpoints.",
        badge_text="Listening history from Last.fm",
    )

    col1, col2, col3 = st.columns(3)
    with col1:
        render_metric_card(
            "Total Listening Events",
            f"{overview.get('total_listening_events', 0):,}",
            "Normalized scrobbles currently available for analysis.",
        )
    with col2:
        render_metric_card(
            "Unique Artists",
            f"{overview.get('total_unique_artists', 0):,}",
            "Distinct artist names in listening history.",
        )
    with col3:
        render_metric_card(
            "Unique Tracks",
            f"{overview.get('total_unique_tracks', 0):,}",
            "Distinct artist-track pairs currently observed.",
        )

    items = monthly_listens.get("items", []) if isinstance(monthly_listens, dict) else []
    if not items:
        st.info("No monthly listens data yet.")
        return

    monthly_df = pd.DataFrame(items)
    monthly_df["month_start"] = pd.to_datetime(monthly_df["month_start"])

    fig = px.area(
        monthly_df,
        x="month_start",
        y="play_count",
        markers=True,
        title="Monthly Listening Volume",
        template="plotly_dark",
    )
    fig.update_layout(
        title_font_size=16,
        xaxis_title="Month",
        yaxis_title="Plays",
        margin=dict(l=10, r=10, t=44, b=10),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
    )
    fig.update_traces(
        line_color="#ff8a3d",
        marker_color="#ff8a3d",
        fillcolor="rgba(255,138,61,0.2)",
    )
    st.plotly_chart(fig, use_container_width=True)

