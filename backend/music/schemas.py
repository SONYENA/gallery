from pydantic import BaseModel, ConfigDict, Field


class TrackResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str = Field(description="곡 제목")
    artist: str
    duration_seconds: int = Field(description="길이(초). 192 → 03:12")
    audio_url: str = Field(description="재생 주소 (미리듣기, 관람 시 재생)")
    license_name: str = Field(description="예: CC BY 4.0")
    license_url: str
    source_url: str = Field(description="Jamendo 원곡 페이지")


class GenreResponse(BaseModel):
    code: str = Field(description="예: calm")
    label: str = Field(description="예: 잔잔한")
    tracks: list[TrackResponse]


class MusicListResponse(BaseModel):
    provider: str = Field(
        default="Jamendo",
        description="화면 하단 \"음악 제공 · Jamendo (CC 라이선스)\"에 사용",
    )
    genres: list[GenreResponse]
