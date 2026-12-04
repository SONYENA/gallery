"""오픈 예약 (E3, E4): 예약 발행, 오픈 알림 받기, 정해진 시각에 자동 오픈."""

from datetime import UTC, datetime, timedelta

from fastapi import status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from core.exceptions import AppError
from exhibitions import repository
from exhibitions import service as exhibitions
from exhibitions.models import Exhibition
from exhibitions.schemas import OpenAlertResponse, ScheduleRequest
from follows.repository import follower_ids
from notifications import service as notifications
from users.models import User

MIN_LEAD = timedelta(minutes=1)
MAX_LEAD = timedelta(days=365)
REMINDER_BEFORE = timedelta(days=1)


def _error(code: str, message: str, field: str | None = None) -> AppError:
    return AppError(status.HTTP_422_UNPROCESSABLE_CONTENT, code, message, field=field)


def _as_utc(value: datetime) -> datetime:
    # 시간대 없이 오면 한국 시간으로 본다.
    if value.tzinfo is None:
        value = value.replace(tzinfo=exhibitions.KST)
    return value.astimezone(UTC)


# ---------- 작가: 예약, 취소, 바로 발행 ----------


def schedule(db: Session, exhibition: Exhibition, data: ScheduleRequest) -> Exhibition:
    if exhibition.status == "published":
        raise _error("ALREADY_PUBLISHED", "이미 발행한 전시회입니다.")
    exhibitions._ensure_publishable(db, exhibition)
    now = datetime.now(UTC)
    opens_at = _as_utc(data.opens_at)
    if opens_at < now + MIN_LEAD:
        raise _error("INVALID_OPEN_TIME", "오픈 일시는 지금보다 뒤로 정해 주세요.", "opens_at")
    if opens_at > now + MAX_LEAD:
        raise _error("INVALID_OPEN_TIME", "오픈 일시는 1년 안으로 정해 주세요.", "opens_at")

    exhibition.status = "scheduled"
    exhibition.opens_at = opens_at
    exhibition.notify_followers_on_open = data.notify_followers
    exhibition.show_poster_before_open = data.show_poster_before_open
    exhibition.show_live_viewers = data.show_live_viewers
    exhibition.share_slug = exhibition.share_slug or exhibitions._new_slug(db)
    # 하루도 안 남았으면 "D-1" 알림은 보내지 않는다.
    exhibition.open_reminder_sent_at = now if opens_at - now <= REMINDER_BEFORE else None
    db.commit()
    return exhibition


def cancel(db: Session, exhibition: Exhibition) -> Exhibition:
    if exhibition.status != "scheduled":
        raise _error("NOT_SCHEDULED", "오픈 예약한 전시회가 아닙니다.")
    exhibition.status = "draft"
    exhibition.opens_at = None
    exhibition.open_reminder_sent_at = None
    db.commit()
    return exhibition


def publish(db: Session, exhibition: Exhibition) -> Exhibition:
    """바로 발행. 예약 중이던 전시는 지금 오픈하고 오픈 알림을 보낸다."""
    if exhibition.status != "scheduled":
        return exhibitions.publish(db, exhibition)
    exhibitions._ensure_publishable(db, exhibition)
    _open(db, exhibition.id, datetime.now(UTC))
    db.refresh(exhibition)
    return exhibition


# ---------- 자동 오픈 ----------


def _open(db: Session, exhibition_id: int, now: datetime) -> bool:
    if not repository.claim_opening(db, exhibition_id, now):
        db.rollback()
        return False
    db.commit()
    exhibition = db.get(Exhibition, exhibition_id)
    recipients = repository.alert_user_ids(db, exhibition_id)
    if exhibition.notify_followers_on_open:
        recipients |= follower_ids(db, exhibition.owner_id)
    notifications.on_exhibition_event(db, exhibition, "exhibition_opened", recipients)
    return True


def run_due(db: Session, now: datetime | None = None) -> dict[str, int]:
    """시간이 된 일을 처리한다: 오픈 하루 전 알림, 오픈. 백그라운드에서 30초마다 부른다."""
    now = now or datetime.now(UTC)
    reminded = opened = 0
    for exhibition_id in repository.due_reminders(db, now, now + REMINDER_BEFORE):
        if repository.claim_reminder(db, exhibition_id, now):
            db.commit()
            exhibition = db.get(Exhibition, exhibition_id)
            notifications.on_exhibition_event(
                db, exhibition, "exhibition_opening_soon", repository.alert_user_ids(db, exhibition_id)
            )
            reminded += 1
        else:
            db.rollback()
    for exhibition_id in repository.due_openings(db, now):
        opened += _open(db, exhibition_id, now)
    return {"reminded": reminded, "opened": opened}


# ---------- 관람자: 오픈 알림 받기 ----------


def _alert_result(db: Session, user: User, exhibition: Exhibition) -> OpenAlertResponse:
    return OpenAlertResponse(
        is_waiting=repository.has_alert(db, user.id, exhibition.id),
        waiting_count=repository.count_alerts(db, exhibition.id),
    )


def add_alert(db: Session, user: User, exhibition_id: int, share_slug: str | None) -> OpenAlertResponse:
    exhibition = exhibitions.get_viewable(db, exhibition_id, user, share_slug, allow_teaser=True)
    if exhibition.status != "scheduled":
        raise _error("NOT_SCHEDULED", "오픈 예정인 전시회가 아닙니다.")
    if not repository.has_alert(db, user.id, exhibition.id):
        repository.add_alert(db, user.id, exhibition.id)
        try:
            db.commit()
        except IntegrityError:
            db.rollback()
    return _alert_result(db, user, exhibition)


def remove_alert(db: Session, user: User, exhibition_id: int, share_slug: str | None) -> OpenAlertResponse:
    exhibition = exhibitions.get_viewable(db, exhibition_id, user, share_slug, allow_teaser=True)
    repository.remove_alert(db, user.id, exhibition.id)
    db.commit()
    return _alert_result(db, user, exhibition)
