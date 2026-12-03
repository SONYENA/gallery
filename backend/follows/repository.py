from sqlalchemy.orm import Session

from follows.models import Follow


def is_following(db: Session, follower_id: int, followee_id: int) -> bool:
    return db.get(Follow, (follower_id, followee_id)) is not None
