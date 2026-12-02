from sqlalchemy import select
from sqlalchemy.orm import Session

from music.models import MusicTrack


def list_active(db: Session) -> list[MusicTrack]:
    return list(
        db.scalars(
            select(MusicTrack)
            .where(MusicTrack.is_active.is_(True))
            .order_by(MusicTrack.sort_order, MusicTrack.id)
        )
    )


def list_all(db: Session) -> list[MusicTrack]:
    return list(db.scalars(select(MusicTrack)))


def get_active(db: Session, track_id: int) -> MusicTrack | None:
    track = db.get(MusicTrack, track_id)
    return track if track is not None and track.is_active else None
