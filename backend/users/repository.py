from sqlalchemy import select
from sqlalchemy.orm import Session

from users.models import User


def get_by_id(db: Session, user_id: int) -> User | None:
    return db.get(User, user_id)


def get_by_username(db: Session, username: str) -> User | None:
    return db.scalar(select(User).where(User.username == username.lower()))


def get_by_email(db: Session, email: str) -> User | None:
    return db.scalar(select(User).where(User.email == email.lower()))


def create(db: Session, username: str, password_hash: str) -> User:
    user = User(username=username, nickname=username, password_hash=password_hash)
    db.add(user)
    db.commit()
    return user
