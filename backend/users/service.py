from fastapi import status
from sqlalchemy.orm import Session

from core.exceptions import AppError
from uploads.service import get_owned_image
from users import repository
from users.models import User
from users.schemas import UpdateMeRequest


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
