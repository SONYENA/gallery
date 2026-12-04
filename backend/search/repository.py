from datetime import date, datetime

from sqlalchemy import ColumnElement, delete, exists, func, or_, select, update
from sqlalchemy.orm import Session

from artworks.models import Artwork, Tag, artwork_tags
from exhibitions.models import Exhibition
from follows.models import Follow
from home.repository import public_exhibitions
from search.models import SearchHistory
from users.models import User


def _like(text: str) -> str:
    # %와 _를 글자 그대로 찾게 한다.
    escaped = text.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    return f"%{escaped}%"


def _contains(column, text: str) -> ColumnElement[bool]:
    return column.ilike(_like(text), escape="\\")


# ---------- 전시회 ----------


def exhibition_match(text: str, tag: str | None) -> ColumnElement[bool]:
    """제목·부제·소개·작가 이름·작품 제목에 text가 들어 있거나, 작품 태그가 tag인 전시."""
    conditions = []
    if text:
        conditions += [
            _contains(Exhibition.title, text),
            _contains(Exhibition.subtitle, text),
            _contains(Exhibition.description, text),
            exists().where(
                User.id == Exhibition.owner_id,
                or_(_contains(User.nickname, text), _contains(User.username, text)),
            ),
            exists().where(Artwork.exhibition_id == Exhibition.id, _contains(Artwork.title, text)),
        ]
    if tag:
        conditions.append(
            exists().where(
                Artwork.exhibition_id == Exhibition.id,
                artwork_tags.c.artwork_id == Artwork.id,
                artwork_tags.c.tag_id == Tag.id,
                Tag.name == tag,
            )
        )
    return or_(*conditions)


# ---------- 작가 ----------


def search_users(db: Session, text: str, limit: int, offset: int) -> tuple[int, list[tuple[User, int]]]:
    """아이디·닉네임에 text가 들어간 사람. 아이디가 똑같은 사람 → 이웃이 많은 사람 순."""
    followers = (
        select(func.count()).where(Follow.followee_id == User.id).correlate(User).scalar_subquery()
    )
    condition = or_(_contains(User.username, text), _contains(User.nickname, text))
    total = db.scalar(select(func.count()).where(condition))
    rows = db.execute(
        select(User, followers)
        .where(condition)
        .order_by((User.username == text.lower()).desc(), followers.desc(), User.id)
        .limit(limit)
        .offset(offset)
    )
    return total, [(user, count) for user, count in rows]


# ---------- 태그 ----------


def search_tags(db: Session, text: str, today: date, limit: int) -> tuple[int, list[tuple[str, int]]]:
    """이름에 text가 들어간 태그 중 공개 전시에 쓰인 것. 쓰인 전시가 많은 순."""
    public = public_exhibitions(today, None).with_only_columns(Exhibition.id).subquery()
    count = func.count(func.distinct(Artwork.exhibition_id))
    query = (
        select(Tag.name, count)
        .join(artwork_tags, artwork_tags.c.tag_id == Tag.id)
        .join(Artwork, Artwork.id == artwork_tags.c.artwork_id)
        .where(Artwork.exhibition_id.in_(select(public.c.id)), _contains(Tag.name, text))
        .group_by(Tag.name)
    )
    total = db.scalar(select(func.count()).select_from(query.subquery()))
    rows = db.execute(query.order_by(count.desc(), Tag.name).limit(limit))
    return total, [(name, n) for name, n in rows]


def popular_tags(db: Session, today: date, limit: int) -> list[str]:
    public = public_exhibitions(today, None).with_only_columns(Exhibition.id).subquery()
    count = func.count(func.distinct(Artwork.exhibition_id))
    rows = db.execute(
        select(Tag.name)
        .join(artwork_tags, artwork_tags.c.tag_id == Tag.id)
        .join(Artwork, Artwork.id == artwork_tags.c.artwork_id)
        .where(Artwork.exhibition_id.in_(select(public.c.id)))
        .group_by(Tag.name)
        .order_by(count.desc(), Tag.name)
        .limit(limit)
    )
    return [name for (name,) in rows]


# ---------- 최근 검색어 ----------


def save_history(db: Session, user_id: int, query: str, now: datetime) -> None:
    result = db.execute(
        update(SearchHistory)
        .where(SearchHistory.user_id == user_id, SearchHistory.query == query)
        .values(searched_at=now)
        .execution_options(synchronize_session=False)
    )
    if result.rowcount == 0:
        db.add(SearchHistory(user_id=user_id, query=query, searched_at=now))


def trim_history(db: Session, user_id: int, keep: int) -> None:
    old = list(
        db.scalars(
            select(SearchHistory.id)
            .where(SearchHistory.user_id == user_id)
            .order_by(SearchHistory.searched_at.desc(), SearchHistory.id.desc())
            .offset(keep)
        )
    )
    if old:
        db.execute(delete(SearchHistory).where(SearchHistory.id.in_(old)))


def recent(db: Session, user_id: int, limit: int) -> list[str]:
    return list(
        db.scalars(
            select(SearchHistory.query)
            .where(SearchHistory.user_id == user_id)
            .order_by(SearchHistory.searched_at.desc(), SearchHistory.id.desc())
            .limit(limit)
        )
    )


def delete_history(db: Session, user_id: int, query: str | None) -> None:
    stmt = delete(SearchHistory).where(SearchHistory.user_id == user_id)
    if query is not None:
        stmt = stmt.where(SearchHistory.query == query)
    db.execute(stmt)


def trending(db: Session, since: datetime, min_people: int, limit: int) -> list[str]:
    """since 이후 여러 사람이 검색한 말. 검색한 사람이 많은 순."""
    people = func.count(SearchHistory.user_id)
    return list(
        db.scalars(
            select(SearchHistory.query)
            .where(SearchHistory.searched_at >= since)
            .group_by(SearchHistory.query)
            .having(people >= min_people)
            .order_by(people.desc(), func.max(SearchHistory.searched_at).desc())
            .limit(limit)
        )
    )
