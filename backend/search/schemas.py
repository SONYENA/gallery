from pydantic import BaseModel, Field

from home.schemas import ExhibitionCard


class ArtistResult(BaseModel):
    id: int
    username: str
    nickname: str
    bio: str | None
    profile_image_url: str | None
    follower_count: int


class TagResult(BaseModel):
    name: str
    exhibition_count: int = Field(description="이 태그가 쓰인 공개 전시 수")


class ExhibitionResults(BaseModel):
    total: int
    items: list[ExhibitionCard]


class ArtistResults(BaseModel):
    total: int
    items: list[ArtistResult]


class TagResults(BaseModel):
    total: int
    items: list[TagResult]


class SearchResponse(BaseModel):
    query: str = Field(description="정리된 검색어")
    exhibitions: ExhibitionResults
    artists: ArtistResults
    tags: TagResults


class KeywordsResponse(BaseModel):
    items: list[str]
