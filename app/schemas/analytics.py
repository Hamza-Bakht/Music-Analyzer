"""Pydantic response schemas for analytics endpoints."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field


class AnalyticsOverviewResponse(BaseModel):
    """High-level counts derived from `listening_events`."""

    total_listening_events: int = Field(description="Total rows in listening_events.")
    total_unique_artists: int = Field(description="Count of distinct artist_name values.")
    total_unique_tracks: int = Field(description="Count of distinct artist_name+track_name pairs.")


class TopArtistItem(BaseModel):
    """Single artist row in top-artist rankings."""

    artist_name: str
    play_count: int


class TopArtistsResponse(BaseModel):
    """Response payload for top artists endpoint."""

    limit: int
    items: list[TopArtistItem]


class TopTrackItem(BaseModel):
    """Single track row in top-track rankings."""

    artist_name: str
    track_name: str
    play_count: int


class TopTracksResponse(BaseModel):
    """Response payload for top tracks endpoint."""

    limit: int
    items: list[TopTrackItem]


class MonthlyListensItem(BaseModel):
    """Single month bucket of listening activity."""

    month_start: datetime = Field(description="UTC month bucket start timestamp.")
    play_count: int = Field(description="Number of listening events in that month.")


class MonthlyListensResponse(BaseModel):
    """Response payload for monthly listens endpoint."""

    items: list[MonthlyListensItem]


class ListenerProfileMetricExplanation(BaseModel):
    """Explains how one profile metric is computed."""

    name: str
    definition: str
    range_hint: str


class ListenerProfileResponse(BaseModel):
    """Profile metrics derived from listening history."""

    loyalty_score: float = Field(description="0-100 score: concentration in favorite artists.")
    exploration_score: float = Field(description="0-100 score: tendency to discover new artists recently.")
    diversity_score: float = Field(description="0-100 score: balance across artists over recent history.")
    recent_taste_drift: float = Field(description="0-100 score: change between recent and prior taste profiles.")
    explanations: list[ListenerProfileMetricExplanation]
