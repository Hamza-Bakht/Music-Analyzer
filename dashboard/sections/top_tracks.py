"""Top tracks section renderer."""

from __future__ import annotations

import pandas as pd
import plotly.express as px
import streamlit as st

from components import render_section_title, render_source_badges


def render_top_tracks(top_tracks_payload: dict) -> None:
    """Render top tracks table and chart."""

    render_section_title(
        "Top Tracks",
        "Most played artist-track pairs from normalized listening events.",
        badge_text="Listening history from Last.fm",
    )
    render_source_badges(["Source: listening_events", "Ranking: play_count"])

    items = top_tracks_payload.get("items", []) if isinstance(top_tracks_payload, dict) else []
    if not items:
        st.info("No top tracks data yet.")
        return

    df = pd.DataFrame(items)
    df["label"] = df["artist_name"] + " - " + df["track_name"]

    display_df = df[["track_name", "artist_name", "play_count"]].rename(
        columns={
            "track_name": "Track",
            "artist_name": "Artist",
            "play_count": "Play Count",
        }
    )
    display_df.index = display_df.index + 1
    st.dataframe(display_df, use_container_width=True, height=320)

    chart_df = df.head(10).sort_values("play_count", ascending=True)
    fig = px.bar(
        chart_df,
        x="play_count",
        y="label",
        orientation="h",
        template="plotly_dark",
        title="Top Tracks by Plays",
    )
    fig.update_layout(
        xaxis_title="Plays",
        yaxis_title="Track",
        margin=dict(l=10, r=10, t=44, b=10),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
    )
    fig.update_traces(marker_color="#ff8a3d")
    st.plotly_chart(fig, use_container_width=True)

