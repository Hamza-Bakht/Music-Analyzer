"""Dashboard theme helpers and custom CSS."""

from __future__ import annotations

import streamlit as st


def apply_page_config() -> None:
    """Set top-level Streamlit page metadata."""

    st.set_page_config(
        page_title="Media Taste Analyzer Dashboard",
        page_icon="🎵",
        layout="wide",
        initial_sidebar_state="expanded",
    )


def apply_custom_css() -> None:
    """Inject dashboard CSS to approximate the target visual style."""

    st.markdown(
        """
        <style>
        :root {
            --bg: #0b1220;
            --panel: #121a2c;
            --panel-alt: #0f1727;
            --text: #e6ecff;
            --muted: #9aa7c7;
            --accent: #ff8a3d;
            --accent-soft: #ff8a3d33;
            --ok: #5ad28f;
            --warn: #ffb84d;
        }

        .stApp {
            background-color: var(--bg);
            color: var(--text);
        }

        div[data-testid="stSidebar"] {
            background: linear-gradient(180deg, #0e1628 0%, #0b1220 100%);
            border-right: 1px solid #1d2740;
        }

        h1, h2, h3 {
            color: var(--text) !important;
            letter-spacing: 0.2px;
        }

        p, li, label, .stMarkdown, .stText {
            color: var(--text);
        }

        .dashboard-card {
            background: linear-gradient(180deg, var(--panel) 0%, var(--panel-alt) 100%);
            border: 1px solid #202b45;
            border-radius: 14px;
            padding: 14px 16px;
            margin-bottom: 14px;
            box-shadow: 0 6px 24px rgba(0, 0, 0, 0.25);
        }

        .metric-title {
            color: var(--muted);
            font-size: 0.86rem;
            margin-bottom: 0.25rem;
            text-transform: uppercase;
            letter-spacing: 0.08em;
        }

        .metric-value {
            color: var(--text);
            font-size: 2rem;
            font-weight: 700;
            line-height: 1.1;
        }

        .accent-pill {
            display: inline-block;
            border: 1px solid var(--accent-soft);
            color: var(--accent);
            background: rgba(255, 138, 61, 0.08);
            border-radius: 999px;
            padding: 2px 10px;
            font-size: 0.8rem;
            margin-left: 6px;
            vertical-align: middle;
        }

        .section-caption {
            color: var(--muted);
            margin-top: -6px;
            margin-bottom: 10px;
            font-size: 0.95rem;
        }

        .source-badge {
            border: 1px solid #2d3959;
            padding: 2px 10px;
            border-radius: 999px;
            background: #111b2f;
            color: #d7def4;
            font-size: 0.8rem;
        }

        .error-box {
            border: 1px solid #5f2c2c;
            background: #2a1418;
            color: #ffd9de;
            border-radius: 10px;
            padding: 10px 12px;
            margin-top: 8px;
        }

        .small-muted {
            color: var(--muted);
            font-size: 0.85rem;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )

