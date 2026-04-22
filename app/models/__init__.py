"""SQLAlchemy ORM models grouped in this package.

Why this package exists
-----------------------
Alembic and the application both need a single place that imports every model module.
Importing a model class registers its ``__table__`` on ``Base.metadata``; if a model
file is never imported, autogenerate will not "see" that table and migrations can drift
from reality.

Convention used here: import concrete model modules below so side effects run at
``import app.models`` time.
"""

from app.models.canonical_artist import CanonicalArtist
from app.models.canonical_track import CanonicalTrack
from app.models.lastfm_album_tag import LastfmAlbumTag
from app.models.lastfm_track_tag import LastfmTrackTag
from app.models.listening_event import ListeningEvent
from app.models.raw_lastfm_scrobble import RawLastfmScrobble
from app.models.raw_spotify_artist import RawSpotifyArtist
from app.models.raw_spotify_recently_played import RawSpotifyRecentlyPlayed
from app.models.raw_spotify_saved_track import RawSpotifySavedTrack
from app.models.raw_spotify_track import RawSpotifyTrack
from app.models.spotify_oauth_token import SpotifyOAuthToken
from app.models.sync_state import SyncState

__all__ = [
    "CanonicalArtist",
    "CanonicalTrack",
    "LastfmAlbumTag",
    "LastfmTrackTag",
    "ListeningEvent",
    "RawLastfmScrobble",
    "RawSpotifyArtist",
    "RawSpotifyRecentlyPlayed",
    "RawSpotifySavedTrack",
    "RawSpotifyTrack",
    "SpotifyOAuthToken",
    "SyncState",
]
