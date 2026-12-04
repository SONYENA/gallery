from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

from home.schemas import ExhibitionCard
from recommendations.moods import Mood


class RecommendRequest(BaseModel):
    """AI 전시 추천 (07)."""

    model_config = ConfigDict(
        json_schema_extra={"example": {"query": "여름 바다, 따뜻한 감성", "moods": ["warm", "emotional"], "exclude_ids": []}}
    )

    query: Annotated[str, StringConstraints(strip_whitespace=True, max_length=100)] = Field(
        default="", description="원하는 전시의 분위기·주제·키워드 (100자)"
    )
    moods: list[Mood] = Field(
        default=[],
        max_length=6,
        description="calm 차분한 · warm 따뜻한 · emotional 감성적인 · lively 활기찬 · vintage 빈티지한 · modern 모던한",
    )
    exclude_ids: list[int] = Field(
        default=[], max_length=30, description="'다시 추천받기'일 때 이미 추천받은 전시 id"
    )

    @model_validator(mode="after")
    def _need_something(self) -> "RecommendRequest":
        if not self.query and not self.moods:
            raise ValueError("원하는 전시를 입력하거나 분위기를 골라 주세요.")
        self.moods = list(dict.fromkeys(self.moods))
        return self


class Recommendation(BaseModel):
    exhibition: ExhibitionCard
    reason: str = Field(description="추천 이유 한 줄 (08의 \"여름의 바다와 일상을 담은 사진 전시회예요.\")")


class RecommendResponse(BaseModel):
    source: Literal["ai", "keyword"] = Field(
        description="ai: Gemini가 고름 · keyword: AI를 쓸 수 없어 단어 매칭으로 고름"
    )
    items: list[Recommendation] = Field(description="최대 3개. 맞는 전시가 없으면 빈 목록")
