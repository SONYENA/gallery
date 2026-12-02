from pydantic import BaseModel, Field


class PlaceResponse(BaseModel):
    id: str = Field(description="카카오 장소 id")
    name: str = Field(description="장소 이름")
    category: str = Field(description="업종 (예: 문화,예술 > 문화시설 > 미술관)")
    road_address: str = Field(description="도로명 주소. 없으면 빈 문자열")
    address: str = Field(description="지번 주소")
    lat: float | None = Field(description="위도")
    lng: float | None = Field(description="경도")
    map_url: str = Field(description="카카오맵 장소 페이지 (\"지도에서 보기\"에 사용)")


class PlaceSearchResponse(BaseModel):
    items: list[PlaceResponse]
