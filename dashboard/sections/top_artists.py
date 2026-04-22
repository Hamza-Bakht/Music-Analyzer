"""Top artists section renderer."""

from __future__ import annotations

import pandas as pd
import plotly.express as px
import streamlit as st

from components import render_section_title, render_source_badges


def render_top_artists(top_artists_payload: dict) -> None:
    """Render top artists table and compact chart."""

    render_section_title(
        "Top Artists",
        "Top artists ranked by play count from listening history.",
        badge_text="Listening history from Last.fm",
    )
    render_source_badges(["Source: listening_events", "Scope: top artists endpoint"])

    items = top_artists_payload.get("items", []) if isinstance(top_artists_payload, dict) else []
    if not items:
        st.info("No top artists data yet.")
        return

    df = pd.DataFrame(items)
    df.index = df.index + 1
    st.dataframe(
        df.rename(columns={"artist_name": "Artist", "play_count": "Play Count"}),
        use_container_width=True,
        height=320,
    )

    chart_df = df.head(10).sort_values("play_count", ascending=True)
    fig = px.bar(
        chart_df,
        x="play_count",
        y="artist_name",
        orientation="h",
        template="plotly_dark",
        title="Top Artists by Plays",
    )
    fig.update_layout(
        xaxis_title="Plays",
        yaxis_title="Artist",
        margin=dict(l=10, r=10, t=44, b=10),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
    )
    fig.update_traces(marker_color="#ff8a3d")
    st.plotly_chart(fig, use_container_width=True)

