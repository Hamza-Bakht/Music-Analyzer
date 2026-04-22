"""Optional Last.fm tag enrichment orchestration."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from sqlalchemy.orm import Session

from app.clients.lastfm_client import LastfmClient
from app.repositories.lastfm_enrichment_repository import LastfmEnrichmentRepository


@dataclass
class LastfmTagEnrichmentSummary:
    """Counters returned by Last.fm tag enrichment flow."""

    candidate_tracks: int = 0
    track_tags_upserted: int = 0
    album_tags_upserted: int = 0
    track_tag_calls_failed: int = 0
    album_tag_calls_failed: int = 0


class LastfmEnrichmentService:
    """Fetches Last.fm top tags and stores them in enrichment tables."""

    def __init__(self, db: Session, client: LastfmClient | None = None) -> None:
        self._db = db
        self._repo = LastfmEnrichmentRepository(db)
        self._client = client or LastfmClient()

    def enrich_top_tags(self, *, limit: int = 100, max_tags_per_item: int = 5) -> LastfmTagEnrichmentSummary:
        """Enrich a sample of distinct Last.fm listens with track/album tags.

        This is intentionally optional and explicit: operators call it manually when they
        want extra semantic metadata for analytics experiments.
        """

        summary = LastfmTagEnrichmentSummary()
        candidates = self._repo.get_distinct_lastfm_tracks_for_enrichment(limit=limit)
        summary.candidate_tracks = len(candidates)

        for mbid, track_name, artist_name, album_name in candidates:
            try:
                track_payload = self._client.get_track_top_tags(track=track_name, artist=artist_name, mbid=mbid)
                for tag_name, tag_count in self._extract_tags(track_payload, max_tags=max_tags_per_item):
                    self._repo.upsert_track_tag(
                        lastfm_track_mbid=mbid,
                        track_name=track_name,
                        artist_name=artist_name,
                        tag_name=tag_name,
                        tag_count=tag_count,
                    )
                    summary.track_tags_upserted += 1
            except Exception:  # noqa: BLE001
                summary.track_tag_calls_failed += 1

            if album_name:
                try:
                    album_payload = self._client.get_album_top_tags(album=album_name, artist=artist_name)
                    for tag_name, tag_count in self._extract_tags(album_payload, max_tags=max_tags_per_item):
                        self._repo.upsert_album_tag(
                            album_name=album_name,
                            artist_name=artist_name,
                            tag_name=tag_name,
                            tag_count=tag_count,
                        )
                        summary.album_tags_upserted += 1
                except Exception:  # noqa: BLE001
                    summary.album_tag_calls_failed += 1

        self._db.commit()
        return summary

    @staticmethod
    def _extract_tags(payload: dict[str, Any], *, max_tags: int) -> list[tuple[str, int | None]]:
        toptags = payload.get("toptags")
        if not isinstance(toptags, dict):
            return []
        tags = toptags.get("tag")
        if isinstance(tags, dict):
            tags = [tags]
        if not isinstance(tags, list):
            return []

        output: list[tuple[str, int | None]] = []
        for raw_tag in tags:
            if not isinstance(raw_tag, dict):
                continue
            name = str(raw_tag.get("name") or "").strip()
            if not name:
                continue
            count_value = raw_tag.get("count")
            tag_count: int | None
            try:
                tag_count = int(count_value) if count_value is not None else None
            except (TypeError, ValueError):
                tag_count = None
            output.append((name, tag_count))
            if len(output) >= max_tags:
                break
        return output
