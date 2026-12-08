from fastapi import status
from sqlalchemy.orm import Session

from artworks import repository as artworks
from core.exceptions import AppError
from exhibitions import repository as exhibition_repository
from exhibitions import service as exhibitions
from follows import repository as follows
from uploads.service import get_owned_image
from users import repository
from users.models import User
from users.schemas import AuthorProfileResponse, MeResponse, UpdateMeRequest, UserResponse


def get_profile(db: Session, user_id: int) -> User:
    user = repository.get_by_id(db, user_id)
    if user is None:
        raise AppError(
            status.HTTP_404_NOT_FOUND, "USER_NOT_FOUND", "존재하지 않는 사용자입니다."
        )
    return user


def update_me(db: Session, user: User, data: UpdateMeRequest) -> User:
    if "nickname" in data.model_fields_set:
        user.nickname = data.nickname
    if "bio" in data.model_fields_set:
        user.bio = data.bio or None
    if "profile_image_id" in data.model_fields_set:
        user.profile_image = (
            None
            if data.profile_image_id is None
            else get_owned_image(db, data.profile_image_id, user.id, "profile_image_id")
        )
    db.commit()
    return user


def to_me(db: Session, user: User) -> MeResponse:
    return MeResponse(
        **UserResponse.model_validate(user).model_dump(),
        follower_count=follows.count_followers(db, user.id),
        following_count=follows.count_following(db, user.id),
        exhibition_count=exhibition_repository.count_by_owner(db, user.id),
        artwork_count=artworks.count_owned(db, user.id),
    )


def to_author_profile(db: Session, user: User, viewer: User | None) -> AuthorProfileResponse:
    return AuthorProfileResponse(
        id=user.id,
        username=user.username,
        nickname=user.nickname,
        bio=user.bio,
        profile_image_url=user.profile_image_url,
        follower_count=follows.count_followers(db, user.id),
        following_count=follows.count_following(db, user.id),
        exhibition_count=exhibitions.count_by_author(db, user.id, viewer),
        is_following=viewer is not None and follows.is_following(db, viewer.id, user.id),
        is_me=viewer is not None and viewer.id == user.id,
    )
