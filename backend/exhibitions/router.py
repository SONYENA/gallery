from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Path, Query, Request, Response, status
from sqlalchemy.orm import Session

from core.database import get_db
from core.exceptions import ErrorResponse
from exhibitions import opening, service
from exhibitions.schemas import (
    AuthorExhibitionsResponse,
    BasicInfoRequest,
    DesignRequest,
    ExhibitionResponse,
    MyExhibitionsResponse,
    OpenAlertResponse,
    PublishCheckResponse,
    ScheduleRequest,
    SettingsRequest,
)
from likes import service as likes
from login.dependencies import CurrentUser, OptionalUser
from users.service import get_profile

router = APIRouter(tags=["전시회"])

DbSession = Annotated[Session, Depends(get_db)]
ExhibitionId = Annotated[int, Path(description="전시회 id")]

UNAUTHORIZED = {401: {"model": ErrorResponse, "description": "인증 실패"}}
NOT_FOUND = {404: {"model": ErrorResponse, "description": "없는 전시회이거나 볼 권한이 없음"}}
INVALID = {422: {"model": ErrorResponse, "description": "입력값 오류"}}
OWNER_ONLY = UNAUTHORIZED | NOT_FOUND | INVALID


@router.post(
    "/exhibitions",
    response_model=ExhibitionResponse,
    status_code=status.HTTP_201_CREATED,
    summary="새 전시회 (임시저장으로 생성)",
    description="빈 전시회를 임시저장 상태로 만듭니다. 이후 기본 정보·꾸미기·공개 설정을 단계별로 저장합니다.",
    responses=UNAUTHORIZED,
)
def create(user: CurrentUser, db: DbSession) -> ExhibitionResponse:
    return service.to_response(db, service.create(db, user), user)


@router.get(
    "/users/me/exhibitions",
    response_model=MyExhibitionsResponse,
    summary="내 전시회 목록",
    description="마이페이지(C1). 최근 수정한 순서. 상태별 개수(전체·공개·임시저장)를 함께 줍니다.",
    responses=UNAUTHORIZED,
)
def list_mine(
    user: CurrentUser,
    db: DbSession,
    status_filter: Annotated[
        Literal["published", "draft", "scheduled"] | None,
        Query(alias="status", description="비우면 전체"),
    ] = None,
) -> MyExhibitionsResponse:
    return service.list_mine(db, user, status_filter)


@router.get(
    "/users/{user_id}/exhibitions",
    response_model=AuthorExhibitionsResponse,
    summary="작가의 전시회 목록 (13, 10-3)",
    description=(
        "로그인하지 않아도 볼 수 있습니다. 보는 사람이 볼 수 있는 발행 전시만, 최근 발행한 순서로 줍니다. "
        "전체 공개(이웃이면 이웃 공개 포함)이고 기간이 끝나 자동 비공개되지 않은 전시입니다. "
        "링크 공개·나만 보기는 넣지 않습니다. 작가 본인에게는 발행한 전시를 모두 줍니다. "
        "10-3 '다른 전시회'는 지금 보는 전시를 `exclude_exhibition_id`로 빼면 됩니다."
    ),
    responses=UNAUTHORIZED | {404: {"model": ErrorResponse, "description": "없는 사용자"}},
)
def list_by_author(
    user_id: Annotated[int, Path(description="작가 id")],
    viewer: OptionalUser,
    db: DbSession,
    exclude_exhibition_id: Annotated[int | None, Query(description="제외할 전시회 id")] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> AuthorExhibitionsResponse:
    author = get_profile(db, user_id)
    return service.list_by_author(db, author.id, viewer, exclude_exhibition_id, limit, offset)


@router.get(
    "/exhibitions/{exhibition_id}",
    response_model=ExhibitionResponse,
    summary="전시회 상세",
    description=(
        "로그인하지 않아도 볼 수 있습니다. 공개 범위에 따라 볼 수 없으면 404입니다. "
        "작가 본인은 임시저장·비공개 전시도 볼 수 있습니다 (`is_owner: true`). "
        "호출할 때 조회수가 1 오릅니다 (작가 본인, 30분 안에 다시 본 경우는 제외)."
    ),
    responses=UNAUTHORIZED | NOT_FOUND,
)
def get(
    exhibition_id: ExhibitionId, viewer: OptionalUser, db: DbSession, request: Request
) -> ExhibitionResponse:
    exhibition = service.get_viewable(db, exhibition_id, viewer, allow_teaser=True)
    likes.record_view(db, exhibition, viewer, request)
    return service.to_response(db, exhibition, viewer)


@router.get(
    "/e/{slug}",
    response_model=ExhibitionResponse,
    summary="공유 링크로 전시회 보기",
    description=(
        "발행 후 받는 `share_slug`로 조회합니다. 링크 공개 전시는 이 주소로만 볼 수 있습니다. "
        "이 전시의 작품·좋아요 API를 부를 때는 `?share_slug=`를 함께 보내세요. 조회수가 1 오릅니다."
    ),
    responses=UNAUTHORIZED | NOT_FOUND,
)
def get_by_slug(
    slug: Annotated[str, Path(max_length=20)], viewer: OptionalUser, db: DbSession, request: Request
) -> ExhibitionResponse:
    exhibition = service.get_by_slug(db, slug, viewer, allow_teaser=True)
    likes.record_view(db, exhibition, viewer, request)
    return service.to_response(db, exhibition, viewer)


@router.patch(
    "/exhibitions/{exhibition_id}",
    response_model=ExhibitionResponse,
    summary="기본 정보 저장 (C2)",
    description=(
        "보낸 항목만 바뀌고, null을 보내면 비웁니다. 임시저장 중에는 비어 있어도 됩니다. "
        "장소(`place`)는 `GET /places/search` 결과 항목을 그대로 보내면 됩니다."
    ),
    responses=OWNER_ONLY,
)
def update_basic(
    exhibition_id: ExhibitionId, data: BasicInfoRequest, user: CurrentUser, db: DbSession
) -> ExhibitionResponse:
    exhibition = service.get_owned(db, exhibition_id, user)
    return service.to_response(db, service.update_basic(db, user, exhibition, data), user)


@router.patch(
    "/exhibitions/{exhibition_id}/design",
    response_model=ExhibitionResponse,
    summary="전시관 꾸미기 저장 (C3, C4)",
    description="보낸 항목만 바뀝니다. 배경음악을 빼려면 `\"music_track_id\": null`을 보냅니다.",
    responses=OWNER_ONLY,
)
def update_design(
    exhibition_id: ExhibitionId, data: DesignRequest, user: CurrentUser, db: DbSession
) -> ExhibitionResponse:
    exhibition = service.get_owned(db, exhibition_id, user)
    return service.to_response(db, service.update_design(db, exhibition, data), user)


@router.patch(
    "/exhibitions/{exhibition_id}/settings",
    response_model=ExhibitionResponse,
    summary="공개 설정 저장 (D6)",
    description="보낸 항목만 바뀝니다.",
    responses=OWNER_ONLY,
)
def update_settings(
    exhibition_id: ExhibitionId, data: SettingsRequest, user: CurrentUser, db: DbSession
) -> ExhibitionResponse:
    exhibition = service.get_owned(db, exhibition_id, user)
    return service.to_response(db, service.update_settings(db, exhibition, data), user)


@router.get(
    "/exhibitions/{exhibition_id}/publish-check",
    response_model=PublishCheckResponse,
    summary="발행 전 확인 (D6)",
    description="기본 정보, 전시관 꾸미기, 작품 등록(1점 이상) 완료 여부와 빠진 항목을 알려줍니다.",
    responses=UNAUTHORIZED | NOT_FOUND,
)
def publish_check(exhibition_id: ExhibitionId, user: CurrentUser, db: DbSession) -> PublishCheckResponse:
    return service.publish_check(db, service.get_owned(db, exhibition_id, user))


@router.post(
    "/exhibitions/{exhibition_id}/publish",
    response_model=ExhibitionResponse,
    summary="전시회 발행 (D7)",
    description=(
        "필수 항목(제목, 카테고리, 대표 이미지, 테마, 레이아웃, 작품 1점 이상)을 확인하고 발행합니다. "
        "빠진 항목이 있으면 422와 함께 `errors`에 모두 알려줍니다. 이미 발행한 전시는 그대로 돌려줍니다."
    ),
    responses=OWNER_ONLY,
)
def publish(exhibition_id: ExhibitionId, user: CurrentUser, db: DbSession) -> ExhibitionResponse:
    exhibition = service.get_owned(db, exhibition_id, user)
    return service.to_response(db, opening.publish(db, exhibition), user)


@router.post(
    "/exhibitions/{exhibition_id}/schedule",
    response_model=ExhibitionResponse,
    summary="오픈 예약 (E4)",
    description=(
        "발행 조건(필수 항목)을 확인하고 오픈 예정(`scheduled`)으로 바꿉니다. 정한 시각이 되면 자동으로 발행되고, "
        "오픈 알림을 받기로 한 사람과 (`notify_followers`면) 이웃에게 알림이 갑니다. 하루 전에는 'D-1' 알림이 갑니다. "
        "이미 예약한 전시는 다시 보내면 시각·옵션이 바뀝니다. 지금 바로 열려면 `POST /exhibitions/{id}/publish`."
    ),
    responses=OWNER_ONLY,
)
def schedule(
    exhibition_id: ExhibitionId, data: ScheduleRequest, user: CurrentUser, db: DbSession
) -> ExhibitionResponse:
    exhibition = service.get_owned(db, exhibition_id, user)
    return service.to_response(db, opening.schedule(db, exhibition, data), user)


@router.delete(
    "/exhibitions/{exhibition_id}/schedule",
    response_model=ExhibitionResponse,
    summary="오픈 예약 취소",
    description="임시저장 상태로 돌아갑니다.",
    responses=OWNER_ONLY,
)
def cancel_schedule(exhibition_id: ExhibitionId, user: CurrentUser, db: DbSession) -> ExhibitionResponse:
    exhibition = service.get_owned(db, exhibition_id, user)
    return service.to_response(db, opening.cancel(db, exhibition), user)


@router.put(
    "/exhibitions/{exhibition_id}/open-alert",
    response_model=OpenAlertResponse,
    summary="오픈 알림 받기 (E3)",
    description="오픈 예정 전시에만 됩니다 (422 `NOT_SCHEDULED`). 이미 신청했어도 200입니다.",
    responses=OWNER_ONLY,
)
def add_open_alert(
    exhibition_id: ExhibitionId,
    user: CurrentUser,
    db: DbSession,
    share_slug: Annotated[str | None, Query(max_length=20, description="링크 공개 전시를 공유 링크로 본 경우")] = None,
) -> OpenAlertResponse:
    return opening.add_alert(db, user, exhibition_id, share_slug)


@router.delete(
    "/exhibitions/{exhibition_id}/open-alert",
    response_model=OpenAlertResponse,
    summary="오픈 알림 받기 취소",
    responses=UNAUTHORIZED | NOT_FOUND,
)
def remove_open_alert(
    exhibition_id: ExhibitionId,
    user: CurrentUser,
    db: DbSession,
    share_slug: Annotated[str | None, Query(max_length=20, description="링크 공개 전시를 공유 링크로 본 경우")] = None,
) -> OpenAlertResponse:
    return opening.remove_alert(db, user, exhibition_id, share_slug)


@router.delete(
    "/exhibitions/{exhibition_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    response_class=Response,
    summary="전시회 삭제 (C5)",
    responses=UNAUTHORIZED | NOT_FOUND,
)
def delete(exhibition_id: ExhibitionId, user: CurrentUser, db: DbSession) -> None:
    service.delete(db, service.get_owned(db, exhibition_id, user))
