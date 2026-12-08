from pydantic import BaseModel, Field


class PresenceResponse(BaseModel):
    live_viewer_count: int | None = Field(
        description="지금 관람 중인 사람 수 (최근 1분). 작가가 '실시간 관람자 수 표시'를 껐으면 작가 본인이 아니면 null"
    )


class LikeResponse(BaseModel):
    """좋아요·취소 결과. 하트 상태와 숫자를 바로 바꿀 수 있게 돌려준다."""

    is_liked: bool
    like_count: int | None = Field(
        description="좋아요 수. 작가가 '좋아요 수 표시'를 끈 전시회는 작가 본인이 아니면 null"
    )
