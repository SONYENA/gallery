import re
from typing import Annotated, Literal

from pydantic import AfterValidator, BaseModel, ConfigDict, Field, StringConstraints

CONTENT_MAX = 500
MAX_BLOCKS = 300

TextStyle = Literal["quote", "body", "heading"]
Align = Literal["left", "center"]
DividerStyle = Literal["line", "space"]

# [보이는 글](주소)  /  [이름]: 주소  /  <주소>
_INLINE_LINK = re.compile(r"\]\(\s*<?([^)\s>]*)")
_REFERENCE_LINK = re.compile(r"^\s*\[[^\]]+\]:\s*<?(\S*?)>?(?:\s|$)", re.MULTILINE)
_AUTOLINK = re.compile(r"<([a-zA-Z][a-zA-Z0-9+.-]*:[^>\s]*)>")


def _markdown(value: str) -> str:
    if any(not ch.isprintable() and ch != "\n" for ch in value):
        raise ValueError("특수 제어 문자는 사용할 수 없습니다.")
    urls = (
        _INLINE_LINK.findall(value) + _REFERENCE_LINK.findall(value) + _AUTOLINK.findall(value)
    )
    for url in urls:
        # javascript: 같은 주소가 링크로 들어가지 않게 한다.
        if not re.match(r"https?://", url, re.IGNORECASE):
            raise ValueError("링크는 http 또는 https 주소만 사용할 수 있습니다.")
    return value


Markdown = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=CONTENT_MAX),
    AfterValidator(_markdown),
]


# ---------- 요청 ----------


class ArtworkBlockInput(BaseModel):
    type: Literal["artwork"]
    artwork_id: int


class TextBlockInput(BaseModel):
    type: Literal["text"]
    style: TextStyle = Field(default="body", description="quote 인용형 · body 본문형 · heading 제목형")
    content: Markdown = Field(
        description=f"1~{CONTENT_MAX}자. 마크다운: **굵게**, *기울임*, [링크](https://...). 줄바꿈 가능"
    )
    align: Align = Field(default="left", description="left 왼쪽 · center 가운데 정렬")


class DividerBlockInput(BaseModel):
    type: Literal["divider"]
    style: DividerStyle = Field(default="line", description="line 구분선 · space 여백")


BlockInput = Annotated[ArtworkBlockInput | TextBlockInput | DividerBlockInput, Field(discriminator="type")]


class BlocksSaveRequest(BaseModel):
    """전시 구성 전체를 관람 순서대로 보낸다. 전시의 작품은 모두 한 번씩 들어 있어야 한다."""

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "blocks": [
                    {"type": "artwork", "artwork_id": 1},
                    {
                        "type": "text",
                        "style": "quote",
                        "content": "여행에서 가장 오래 기억에 남는 건\n유명한 장소가 아니라, **우연히** 걸어 들어간 길이었어요.",
                        "align": "left",
                    },
                    {"type": "divider", "style": "line"},
                ]
            }
        }
    )

    blocks: list[BlockInput] = Field(max_length=MAX_BLOCKS)


# ---------- 응답 ----------


class BlockArtwork(BaseModel):
    id: int
    number: int = Field(description="작품 번호 (\"01 바다의 오후\"의 01)")
    title: str | None = Field(description="제목이 없으면 null")
    image_url: str
    year: int | None
    medium: str | None


class BlockText(BaseModel):
    style: TextStyle
    content: str = Field(description="마크다운. 프론트는 HTML 태그를 그대로 그리지 않게 표시해야 합니다")
    align: Align


class BlockDivider(BaseModel):
    style: DividerStyle


class BlockResponse(BaseModel):
    id: int
    type: Literal["artwork", "text", "divider"]
    artwork: BlockArtwork | None = Field(description="type이 artwork일 때")
    text: BlockText | None = Field(description="type이 text일 때")
    divider: BlockDivider | None = Field(description="type이 divider일 때")


class BlocksResponse(BaseModel):
    intro: str | None = Field(description="맨 위에 고정되는 전시 소개글 (전시회 `description`)")
    items: list[BlockResponse]
