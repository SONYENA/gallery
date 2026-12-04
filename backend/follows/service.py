from datetime import datetime

from fastapi import status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from core.exceptions import AppError
from follows import repository
from follows.schemas import FollowListResponse, FollowResponse, FollowUser
from notifications import service as notifications
from users.models import User
from users.service import get_profile


def _result(db: Session, viewer: User, target: User) -> FollowResponse:
    return FollowResponse(
        user_id=target.id,
        is_following=repository.is_following(db, viewer.id, target.id),
        follower_count=repository.count_followers(db, target.id),
    )


def follow(db: Session, viewer: User, user_id: int) -> FollowResponse:
    target = get_profile(db, user_id)
    if target.id == viewer.id:
        raise AppError(
            status.HTTP_422_UNPROCESSABLE_CONTENT, "CANNOT_FOLLOW_SELF", "나를 이웃으로 추가할 수 없습니다."
        )
    if not repository.is_following(db, viewer.id, target.id):
        repository.add(db, viewer.id, target.id)
        try:
            db.commit()
        except IntegrityError:
            # 같은 요청이 동시에 들어와 이미 추가된 경우. 결과는 같으므로 성공으로 본다.
            db.rollback()
        else:
            notifications.on_follow(db, viewer, target)
    return _result(db, viewer, target)


def unfollow(db: Session, viewer: User, user_id: int) -> FollowResponse:
    target = get_profile(db, user_id)
    repository.remove(db, viewer.id, target.id)
    db.commit()
    return _result(db, viewer, target)


def _to_list(
    db: Session, viewer: User, rows: list[tuple[User, datetime]], total: int
) -> FollowListResponse:
    mine = repository.following_ids(db, viewer.id, [user.id for user, _ in rows])
    return FollowListResponse(
        total=total,
        items=[
            FollowUser(
                id=user.id,
                username=user.username,
                nickname=user.nickname,
                bio=user.bio,
                profile_image_url=user.profile_image_url,
                is_following=user.id in mine,
                is_me=user.id == viewer.id,
                followed_at=followed_at,
            )
            for user, followed_at in rows
        ],
    )


def list_following(db: Session, viewer: User, user_id: int, limit: int, offset: int) -> FollowListResponse:
    user = get_profile(db, user_id)
    rows = repository.list_following(db, user.id, limit, offset)
    return _to_list(db, viewer, rows, repository.count_following(db, user.id))


def list_followers(db: Session, viewer: User, user_id: int, limit: int, offset: int) -> FollowListResponse:
    user = get_profile(db, user_id)
    rows = repository.list_followers(db, user.id, limit, offset)
    return _to_list(db, viewer, rows, repository.count_followers(db, user.id))
