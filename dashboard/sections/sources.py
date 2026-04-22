"""Data source transparency section renderer."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from components import render_section_title


def render_sources(recent_events_payload: list[dict] | None) -> None:
    """Render source-of-truth explanation and sample raw events."""

    render_section_title(
        "Sources",
        "Project status and data lineage. This section is intentionally explicit.",
        badge_text="Data source transparency",
    )

    st.markdown(
        """
        - **Listening history from Last.fm:** metrics like overview counts, top artists/tracks,
          monthly trends, and listener profile are currently driven by normalized
          `listening_events` (fed mainly by Last.fm ingestion).
        - **Spotify-enriched metadata:** Spotify data currently strengthens canonical artist/track
          metadata and enrichment layers. It is not yet used to claim fully blended listening metrics.
        - **Mixed-source metrics:** only used when backend endpoints explicitly support it.
        """
    )

    st.markdown("#### Recent Last.fm-Derived Events")
    if not recent_events_payload:
        st.info("No recent event sample available.")
        return

    df = pd.DataFrame(recent_events_payload)
    selected_cols = [c for c in ["occurred_at", "artist_name", "track_name", "album_name", "source"] if c in df.columns]
    if selected_cols:
        df = df[selected_cols]
    st.dataframe(df, use_container_width=True, height=280)

