"""작품 꾸미기 (D3) 선택지와 기본값."""

from typing import Literal

Frame = Literal["none", "black", "wood", "gold"]
Mat = Literal["none", "narrow", "normal", "wide"]
CaptionPosition = Literal["bottom", "right", "hidden"]
DisplaySize = Literal["small", "medium", "large"]

# "초기화" 버튼을 누르면 돌아가는 값
DEFAULT_STYLE = {
    "frame": "none",
    "mat": "none",
    "caption_position": "bottom",
    "display_size": "medium",
    "spotlight": False,
}

MAX_TAGS = 10
MAX_ARTWORKS_PER_EXHIBITION = 100
