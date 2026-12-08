from sqlalchemy.orm import Session

from music import repository
from music.genres import GENRES
from music.schemas import GenreResponse, MusicListResponse, TrackResponse


def list_tracks(db: Session) -> MusicListResponse:
    by_genre: dict[str, list[TrackResponse]] = {}
    for track in repository.list_active(db):
        by_genre.setdefault(track.genre, []).append(TrackResponse.model_validate(track))

    # 곡이 없는 장르는 빈 칸이 보이지 않도록 뺀다.
    return MusicListResponse(
        genres=[
            GenreResponse(code=genre.code, label=genre.label, tracks=by_genre[genre.code])
            for genre in GENRES
            if by_genre.get(genre.code)
        ]
    )
