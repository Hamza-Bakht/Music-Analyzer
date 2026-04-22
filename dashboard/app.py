"""Streamlit dashboard entrypoint for Media Taste Analyzer."""

from __future__ import annotations

from datetime import date, timedelta

import streamlit as st

from api_client import MediaTasteApiClient
from components import render_error
from sections.listener_profile import render_listener_profile
from sections.monthly_trends import render_monthly_trends
from sections.overview import render_overview
from sections.sources import render_sources
from sections.top_artists import render_top_artists
from sections.top_tracks import render_top_tracks
from theme import apply_custom_css, apply_page_config


def _load_data(
    base_url: str,
    top_limit: int,
    debug_limit: int,
    *,
    start_date_iso: str | None,
    end_date_iso: str | None,
) -> dict:
    """Fetch all primary dashboard payloads from backend APIs."""

    client = MediaTasteApiClient(base_url=base_url)
    results = {
        "overview": client.get_overview(start_date=start_date_iso, end_date=end_date_iso),
        "top_artists": client.get_top_artists(limit=top_limit, start_date=start_date_iso, end_date=end_date_iso),
        "top_tracks": client.get_top_tracks(limit=top_limit, start_date=start_date_iso, end_date=end_date_iso),
        "monthly_listens": client.get_monthly_listens(start_date=start_date_iso, end_date=end_date_iso),
        "listener_profile": client.get_listener_profile(start_date=start_date_iso, end_date=end_date_iso),
        "recent_events": client.get_recent_lastfm_events(limit=debug_limit),
    }
    return results


def _first_error(results: dict) -> str | None:
    for result in results.values():
        if not result.ok:
            return result.error or "Unknown backend error."
    return None


def main() -> None:
    """Render the full single-page dashboard."""

    apply_page_config()
    apply_custom_css()

    st.title("Media Taste Analyzer")
    st.caption("Portfolio dashboard using real backend analytics endpoints.")

    with st.sidebar:
        st.markdown("## Controls")
        base_url = st.text_input("Backend URL", value=st.session_state.get("backend_url", "http://127.0.0.1:8000"))
        st.session_state["backend_url"] = base_url

        st.markdown("### Date Range")
        preset = st.selectbox(
            "Preset",
            options=[
                "last 90 days",
                "last 30 days",
                "last 6 months",
                "last 12 months",
                "all time",
                "custom",
            ],
            index=0,
            help="Default recommendation: last 90 days for a good signal-to-noise balance.",
        )

        today = date.today()
        selected_start: date | None = None
        selected_end: date | None = today
        if preset == "last 30 days":
            selected_start = today - timedelta(days=29)
        elif preset == "last 90 days":
            selected_start = today - timedelta(days=89)
        elif preset == "last 6 months":
            selected_start = today - timedelta(days=182)
        elif preset == "last 12 months":
            selected_start = today - timedelta(days=365)
        elif preset == "all time":
            selected_start = None
            selected_end = None
        elif preset == "custom":
            selected_start = st.date_input("Start date", value=today - timedelta(days=89))
            selected_end = st.date_input("End date", value=today)

        if selected_start and selected_end and selected_start > selected_end:
            st.error("Start date must be earlier than or equal to end date.")
            st.stop()

        start_date_iso = selected_start.isoformat() if selected_start else None
        end_date_iso = selected_end.isoformat() if selected_end else None

        top_limit = st.slider("Top lists limit", min_value=5, max_value=50, value=10, step=1)
        debug_limit = st.slider("Recent events sample", min_value=5, max_value=50, value=20, step=1)

        refresh = st.button("Refresh Data", type="primary", use_container_width=True)

        st.markdown("### Optional Last.fm Sync")
        run_sync = st.button("Run Last.fm Sync", use_container_width=True)
        sync_user_override = st.text_input("Sync user override (optional)", value="")

        st.markdown("### Sections")
        st.markdown(
            """
            - [Overview](#overview)
            - [Top Artists](#top-artists)
            - [Top Tracks](#top-tracks)
            - [Monthly Trends](#monthly-trends)
            - [Listener Profile](#listener-profile)
            - [Sources](#sources)
            """
        )

    if start_date_iso and end_date_iso:
        st.info(f"Active date range: **{start_date_iso}** to **{end_date_iso}** (both inclusive by day)")
    else:
        st.info("Active date range: **All time**")

    if run_sync:
        client = MediaTasteApiClient(base_url=base_url)
        with st.spinner("Running Last.fm sync..."):
            sync_result = client.run_lastfm_sync(
                user=sync_user_override.strip() or None,
            )
        if sync_result.ok:
            payload = sync_result.data or {}
            st.success(
                "Last.fm sync completed: "
                f"status={payload.get('sync_status')} | mode={payload.get('mode')} | "
                f"pages={payload.get('pages_processed')} | inserted={payload.get('events_created')}"
            )
            refresh = True
        else:
            render_error(sync_result.error or "Failed to run Last.fm sync.")

    with st.spinner("Loading dashboard data..."):
        results = _load_data(
            base_url=base_url,
            top_limit=int(top_limit),
            debug_limit=int(debug_limit),
            start_date_iso=start_date_iso,
            end_date_iso=end_date_iso,
        )

    error_message = _first_error(results)
    if error_message:
        render_error(error_message)
        st.info("Dashboard sections below will render only if their data loaded successfully.")

    st.markdown("<a id='overview'></a>", unsafe_allow_html=True)
    if results["overview"].ok and results["monthly_listens"].ok:
        render_overview(results["overview"].data, results["monthly_listens"].data)
    else:
        st.subheader("Overview")
        render_error(results["overview"].error or results["monthly_listens"].error or "Overview data unavailable.")

    st.markdown("<a id='top-artists'></a>", unsafe_allow_html=True)
    if results["top_artists"].ok:
        render_top_artists(results["top_artists"].data)
    else:
        st.subheader("Top Artists")
        render_error(results["top_artists"].error or "Top artists data unavailable.")

    st.markdown("<a id='top-tracks'></a>", unsafe_allow_html=True)
    if results["top_tracks"].ok:
        render_top_tracks(results["top_tracks"].data)
    else:
        st.subheader("Top Tracks")
        render_error(results["top_tracks"].error or "Top tracks data unavailable.")

    st.markdown("<a id='monthly-trends'></a>", unsafe_allow_html=True)
    if results["monthly_listens"].ok:
        render_monthly_trends(results["monthly_listens"].data)
    else:
        st.subheader("Monthly Trends")
        render_error(results["monthly_listens"].error or "Monthly trends data unavailable.")

    st.markdown("<a id='listener-profile'></a>", unsafe_allow_html=True)
    if results["listener_profile"].ok:
        render_listener_profile(results["listener_profile"].data)
    else:
        st.subheader("Listener Profile")
        render_error(results["listener_profile"].error or "Listener profile data unavailable.")

    st.markdown("<a id='sources'></a>", unsafe_allow_html=True)
    render_sources(results["recent_events"].data if results["recent_events"].ok else None)


if __name__ == "__main__":
    main()

