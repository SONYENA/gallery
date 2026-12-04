from datetime import UTC, datetime, timedelta

from fastapi import status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from core.exceptions import AppError
from home import repository as home
from home.service import cards, popular_range
from search import repository
from search.schemas import (
    ArtistResult,
    ArtistResults,
    ExhibitionResults,
    KeywordsResponse,
    SearchResponse,
    TagResult,
    TagResults,
)
from users.models import User

RECENT_KEEP = 10
SUGGESTION_SIZE = 5
TRENDING_WINDOW = timedelta(days=7)
# 다른 사람이 검색한 말이 그대로 드러나지 않게, 이만큼 여러 사람이 검색한 말만 추천한다.
TRENDING_MIN_PEOPLE = 2


def normalize(q: str) -> tuple[str, str | None]:
    """검색어 정리. (본문 검색어, 태그 검색어)

    "#바다"처럼 #로 시작하면 태그로만 찾는다.
    """
    text = " ".join(q.split())
    if not text or text == "#":
        raise AppError(status.HTTP_422_UNPROCESSABLE_CONTENT, "EMPTY_QUERY", "검색어를 입력해 주세요.", field="q")
    if text.startswith("#"):
        return "", text.lstrip("#").strip().lower()
    # 태그는 띄어쓰기가 없으므로 한 단어일 때만 태그로도 찾는다.
    return text, (text.lower() if " " not in text else None)


def _exhibitions(db: Session, viewer: User | None, text: str, tag: str | None, limit: int, offset: int) -> ExhibitionResults:
    today, since = popular_range()
    total, items = home.list_public(
        db, today, since, None, "popular", limit, offset, where=repository.exhibition_match(text, tag)
    )
    return ExhibitionResults(total=total, items=cards(db, items, viewer))


def _artists(db: Session, text: str, limit: int, offset: int) -> ArtistResults:
    total, rows = repository.search_users(db, text, limit, offset)
    return ArtistResults(
        total=total,
        items=[
            ArtistResult(
                id=u.id,
                username=u.username,
                nickname=u.nickname,
                bio=u.bio,
                profile_image_url=u.profile_image_url,
                follower_count=count,
            )
            for u, count in rows
        ],
    )


def _remember(db: Session, user: User | None, query: str) -> None:
    if user is None:
        return
    repository.save_history(db, user.id, query[:50], datetime.now(UTC))
    repository.trim_history(db, user.id, RECENT_KEEP)
    try:
        db.commit()
    except IntegrityError:
        # 같은 검색을 동시에 두 번 보낸 경우
        db.rollback()


def search(db: Session, viewer: User | None, q: str, limit: int) -> SearchResponse:
    text, tag = normalize(q)
    query = text or f"#{tag}"
    today, _ = popular_range()
    tag_total, tag_rows = repository.search_tags(db, tag or text, today, limit) if (tag or text) else (0, [])
    response = SearchResponse(
        query=query,
        exhibitions=_exhibitions(db, viewer, text, tag, limit, 0),
        artists=_artists(db, text, limit, 0) if text else ArtistResults(total=0, items=[]),
        tags=TagResults(total=tag_total, items=[TagResult(name=n, exhibition_count=c) for n, c in tag_rows]),
    )
    _remember(db, viewer, query)
    return response


def search_exhibitions(db: Session, viewer: User | None, q: str, limit: int, offset: int) -> ExhibitionResults:
    text, tag = normalize(q)
    return _exhibitions(db, viewer, text, tag, limit, offset)


def search_artists(db: Session, q: str, limit: int, offset: int) -> ArtistResults:
    text, _ = normalize(q)
    if not text:
        return ArtistResults(total=0, items=[])
    return _artists(db, text, limit, offset)


def recent(db: Session, user: User) -> KeywordsResponse:
    return KeywordsResponse(items=repository.recent(db, user.id, RECENT_KEEP))


def delete_recent(db: Session, user: User, q: str | None) -> None:
    repository.delete_history(db, user.id, " ".join(q.split()) if q is not None else None)
    db.commit()


def suggestions(db: Session) -> KeywordsResponse:
    """추천 검색어: 최근 7일 동안 여러 사람이 검색한 말. 모자라면 인기 태그로 채운다."""
    now = datetime.now(UTC)
    items = repository.trending(db, now - TRENDING_WINDOW, TRENDING_MIN_PEOPLE, SUGGESTION_SIZE)
    if len(items) < SUGGESTION_SIZE:
        today, _ = popular_range()
        for tag in repository.popular_tags(db, today, SUGGESTION_SIZE * 2):
            if len(items) >= SUGGESTION_SIZE:
                break
            if tag not in items and f"#{tag}" not in items:
                items.append(tag)
    return KeywordsResponse(items=items)
