from datetime import datetime

from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from follows.models import Follow
from users.models import User


def is_following(db: Session, follower_id: int, followee_id: int) -> bool:
    return db.get(Follow, (follower_id, followee_id)) is not None


def following_ids(db: Session, follower_id: int, user_ids: list[int]) -> set[int]:
    """user_ids 중에서 follower가 이웃으로 추가한 사람의 id."""
    if not user_ids:
        return set()
    return set(
        db.scalars(
            select(Follow.followee_id).where(
                Follow.follower_id == follower_id, Follow.followee_id.in_(user_ids)
            )
        )
    )


def add(db: Session, follower_id: int, followee_id: int) -> None:
    db.add(Follow(follower_id=follower_id, followee_id=followee_id))


def remove(db: Session, follower_id: int, followee_id: int) -> None:
    db.execute(
        delete(Follow).where(Follow.follower_id == follower_id, Follow.followee_id == followee_id)
    )


def count_followers(db: Session, user_id: int) -> int:
    return db.scalar(select(func.count()).where(Follow.followee_id == user_id))


def count_following(db: Session, user_id: int) -> int:
    return db.scalar(select(func.count()).where(Follow.follower_id == user_id))


def list_following(
    db: Session, user_id: int, limit: int, offset: int
) -> list[tuple[User, datetime]]:
    """user가 이웃으로 추가한 사람들. 최근에 추가한 순서."""
    query = (
        select(User, Follow.created_at)
        .join(Follow, Follow.followee_id == User.id)
        .where(Follow.follower_id == user_id)
        .order_by(Follow.created_at.desc(), User.id.desc())
        .limit(limit)
        .offset(offset)
    )
    return [(user, created_at) for user, created_at in db.execute(query)]


def list_followers(
    db: Session, user_id: int, limit: int, offset: int
) -> list[tuple[User, datetime]]:
    """user를 이웃으로 추가한 사람들. 최근에 추가한 순서."""
    query = (
        select(User, Follow.created_at)
        .join(Follow, Follow.follower_id == User.id)
        .where(Follow.followee_id == user_id)
        .order_by(Follow.created_at.desc(), User.id.desc())
        .limit(limit)
        .offset(offset)
    )
    return [(user, created_at) for user, created_at in db.execute(query)]


def follower_ids(db: Session, user_id: int) -> set[int]:
    return set(db.scalars(select(Follow.follower_id).where(Follow.followee_id == user_id)))
