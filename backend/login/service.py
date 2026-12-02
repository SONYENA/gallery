import hashlib
import secrets
from datetime import UTC, datetime, timedelta

from fastapi import status
from sqlalchemy.orm import Session

from core.config import get_settings
from core.exceptions import AppError
from core.security import create_access_token, verify_password
from login import repository as tokens
from login.models import RefreshToken
from login.schemas import LoginRequest, TokenResponse
from users import repository as users


def _now() -> datetime:
    # DB는 시간대 없이 UTC로 저장하므로, 비교할 때도 시간대 없는 UTC를 쓴다.
    return datetime.now(UTC).replace(tzinfo=None)


def _hash(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def _invalid_refresh() -> AppError:
    return AppError(
        status.HTTP_401_UNAUTHORIZED,
        "INVALID_REFRESH_TOKEN",
        "로그인이 만료되었습니다. 다시 로그인해 주세요.",
    )


def _issue_tokens(db: Session, user_id: int, now: datetime) -> TokenResponse:
    lifetime = timedelta(days=get_settings().refresh_token_expire_days)
    refresh_token = secrets.token_urlsafe(32)
    tokens.add(
        db,
        RefreshToken(
            user_id=user_id,
            token_hash=_hash(refresh_token),
            expires_at=now + lifetime,
            created_at=now,
        ),
    )
    db.commit()

    access_token, expires_in = create_access_token(user_id)
    return TokenResponse(
        access_token=access_token,
        expires_in=expires_in,
        refresh_token=refresh_token,
        refresh_expires_in=int(lifetime.total_seconds()),
    )


def login(db: Session, data: LoginRequest) -> TokenResponse:
    if "@" in data.identifier:
        user = users.get_by_email(db, data.identifier)
    else:
        user = users.get_by_username(db, data.identifier)

    if not verify_password(data.password, user.password_hash if user else None):
        # 가입 여부가 드러나지 않도록 실패 사유를 구분하지 않는다.
        raise AppError(
            status.HTTP_401_UNAUTHORIZED,
            "INVALID_CREDENTIALS",
            "아이디(이메일) 또는 비밀번호가 올바르지 않습니다.",
        )

    now = _now()
    tokens.delete_expired_for_user(db, user.id, now)
    return _issue_tokens(db, user.id, now)


def refresh(db: Session, refresh_token: str) -> TokenResponse:
    now = _now()
    token = tokens.get_by_hash_for_update(db, _hash(refresh_token))
    if token is None or token.expires_at <= now:
        db.rollback()
        raise _invalid_refresh()

    if token.revoked_at is not None:
        # 이미 쓴 토큰이 다시 들어왔다 = 토큰이 유출됐을 수 있다.
        # 진짜 사용자와 공격자를 구분할 수 없으므로 모든 기기를 로그아웃시킨다.
        tokens.revoke_all_for_user(db, token.user_id, now)
        db.commit()
        raise _invalid_refresh()

    token.revoked_at = now
    return _issue_tokens(db, token.user_id, now)


def logout(db: Session, refresh_token: str) -> None:
    # 교체되어 쓸 수 없게 된 토큰과 구분하려고 무효 표시 대신 삭제한다.
    # 그래야 로그아웃한 토큰이 다시 들어와도 유출로 오인해 다른 기기까지 로그아웃시키지 않는다.
    token = tokens.get_by_hash_for_update(db, _hash(refresh_token))
    if token is not None and token.revoked_at is None:
        tokens.remove(db, token)
    db.commit()
