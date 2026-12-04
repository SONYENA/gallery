from datetime import datetime

from sqlalchemy import delete, func, select, update
from sqlalchemy.orm import Session

from exhibitions.models import Exhibition
from likes.models import ArtworkLike, ExhibitionLike, ExhibitionPresence, ExhibitionView

# ---------- 전시회 좋아요 ----------


def exhibition_liked(db: Session, user_id: int, exhibition_id: int) -> bool:
    return db.get(ExhibitionLike, (user_id, exhibition_id)) is not None


def add_exhibition_like(db: Session, user_id: int, exhibition_id: int) -> None:
    db.add(ExhibitionLike(user_id=user_id, exhibition_id=exhibition_id))


def remove_exhibition_like(db: Session, user_id: int, exhibition_id: int) -> None:
    db.execute(
        delete(ExhibitionLike).where(
            ExhibitionLike.user_id == user_id, ExhibitionLike.exhibition_id == exhibition_id
        )
    )


def exhibition_like_counts(db: Session, exhibition_ids: list[int]) -> dict[int, int]:
    if not exhibition_ids:
        return {}
    rows = db.execute(
        select(ExhibitionLike.exhibition_id, func.count())
        .where(ExhibitionLike.exhibition_id.in_(exhibition_ids))
        .group_by(ExhibitionLike.exhibition_id)
    )
    return {exhibition_id: count for exhibition_id, count in rows}


# ---------- 작품 좋아요 ----------


def artwork_liked(db: Session, user_id: int, artwork_id: int) -> bool:
    return db.get(ArtworkLike, (user_id, artwork_id)) is not None


def add_artwork_like(db: Session, user_id: int, artwork_id: int) -> None:
    db.add(ArtworkLike(user_id=user_id, artwork_id=artwork_id))


def remove_artwork_like(db: Session, user_id: int, artwork_id: int) -> None:
    db.execute(
        delete(ArtworkLike).where(ArtworkLike.user_id == user_id, ArtworkLike.artwork_id == artwork_id)
    )


def artwork_like_counts(db: Session, artwork_ids: list[int]) -> dict[int, int]:
    if not artwork_ids:
        return {}
    rows = db.execute(
        select(ArtworkLike.artwork_id, func.count())
        .where(ArtworkLike.artwork_id.in_(artwork_ids))
        .group_by(ArtworkLike.artwork_id)
    )
    return {artwork_id: count for artwork_id, count in rows}


def liked_artwork_ids(db: Session, user_id: int, artwork_ids: list[int]) -> set[int]:
    if not artwork_ids:
        return set()
    return set(
        db.scalars(
            select(ArtworkLike.artwork_id).where(
                ArtworkLike.user_id == user_id, ArtworkLike.artwork_id.in_(artwork_ids)
            )
        )
    )


# ---------- 조회수 ----------


def refresh_view_if_older(
    db: Session, exhibition_id: int, viewer_key: str, now: datetime, cutoff: datetime
) -> bool:
    """마지막으로 센 시각이 cutoff보다 오래됐으면 지금으로 바꾸고 True."""
    result = db.execute(
        update(ExhibitionView)
        .where(
            ExhibitionView.exhibition_id == exhibition_id,
            ExhibitionView.viewer_key == viewer_key,
            ExhibitionView.viewed_at < cutoff,
        )
        .values(viewed_at=now)
        .execution_options(synchronize_session=False)
    )
    return result.rowcount == 1


def add_view(db: Session, exhibition_id: int, viewer_key: str, viewed_at: datetime) -> None:
    db.add(ExhibitionView(exhibition_id=exhibition_id, viewer_key=viewer_key, viewed_at=viewed_at))


def increase_view_count(db: Session, exhibition_id: int) -> None:
    # 조회수가 바뀌어도 "최근 수정" 시각은 그대로 둔다 (onupdate가 덮어쓰지 않게 직접 지정).
    db.execute(
        update(Exhibition)
        .where(Exhibition.id == exhibition_id)
        .values(view_count=Exhibition.view_count + 1, updated_at=Exhibition.updated_at)
        .execution_options(synchronize_session=False)
    )


# ---------- 지금 관람 중 ----------


def touch_presence(db: Session, exhibition_id: int, viewer_key: str, now: datetime) -> bool:
    """이미 있으면 시각만 바꾸고 True."""
    result = db.execute(
        update(ExhibitionPresence)
        .where(ExhibitionPresence.exhibition_id == exhibition_id, ExhibitionPresence.viewer_key == viewer_key)
        .values(last_seen_at=now)
        .execution_options(synchronize_session=False)
    )
    return result.rowcount == 1


def add_presence(db: Session, exhibition_id: int, viewer_key: str, now: datetime) -> None:
    db.add(ExhibitionPresence(exhibition_id=exhibition_id, viewer_key=viewer_key, last_seen_at=now))


def count_present(db: Session, exhibition_id: int, since: datetime) -> int:
    return db.scalar(
        select(func.count()).where(
            ExhibitionPresence.exhibition_id == exhibition_id, ExhibitionPresence.last_seen_at >= since
        )
    )


def delete_stale_presence(db: Session, before: datetime) -> int:
    return db.execute(delete(ExhibitionPresence).where(ExhibitionPresence.last_seen_at < before)).rowcount
