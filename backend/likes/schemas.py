from pydantic import BaseModel, Field


class LikeResponse(BaseModel):
    """좋아요·취소 결과. 하트 상태와 숫자를 바로 바꿀 수 있게 돌려준다."""

    is_liked: bool
    like_count: int | None = Field(
        description="좋아요 수. 작가가 '좋아요 수 표시'를 끈 전시회는 작가 본인이 아니면 null"
    )
