"""Reusable Streamlit UI components for dashboard consistency."""

from __future__ import annotations

from typing import Iterable

import streamlit as st


def render_section_title(title: str, caption: str, badge_text: str | None = None) -> None:
    """Render a section heading with optional source/status badge."""

    if badge_text:
        st.markdown(
            f"<h2>{title} <span class='accent-pill'>{badge_text}</span></h2>",
            unsafe_allow_html=True,
        )
    else:
        st.markdown(f"## {title}")
    st.markdown(f"<div class='section-caption'>{caption}</div>", unsafe_allow_html=True)


def render_metric_card(title: str, value: str, footnote: str | None = None) -> None:
    """Render a stylized metric card."""

    footnote_html = f"<div class='small-muted'>{footnote}</div>" if footnote else ""
    st.markdown(
        f"""
        <div class="dashboard-card">
            <div class="metric-title">{title}</div>
            <div class="metric-value">{value}</div>
            {footnote_html}
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_card_container_start() -> None:
    """Start a generic card container."""

    st.markdown("<div class='dashboard-card'>", unsafe_allow_html=True)


def render_card_container_end() -> None:
    """End a generic card container."""

    st.markdown("</div>", unsafe_allow_html=True)


def render_error(message: str) -> None:
    """Render a styled error block."""

    st.markdown(f"<div class='error-box'>{message}</div>", unsafe_allow_html=True)


def render_source_badges(items: Iterable[str]) -> None:
    """Render compact source badges."""

    badges = " ".join(f"<span class='source-badge'>{item}</span>" for item in items)
    st.markdown(badges, unsafe_allow_html=True)

