"""전시회에서 고를 수 있는 값들. 화면 표시용 이름은 프론트가 코드에 맞춰 보여준다."""

from typing import Literal

# 화면 5, C2 (순서대로 표시)
CATEGORIES = {
    "travel": "여행",
    "daily": "일상",
    "landscape": "풍경",
    "portrait": "인물",
    "film": "필름사진",
    "music": "음악",
    "art": "전시·예술",
    "etc": "기타",
}
Category = Literal["travel", "daily", "landscape", "portrait", "film", "music", "art", "etc"]

# 화면 C3
Theme = Literal["modern_white", "warm_beige", "dark_gallery", "classic_wood"]
Layout = Literal["wall", "grid", "slide"]
# 화면 C4
Font = Literal["serif", "sans"]
CoverStyle = Literal["image_full", "image_title", "title_only"]
# 화면 D6
Visibility = Literal["public", "followers", "link", "private"]
# scheduled: 오픈 예약 (E4). 오픈 시각이 되면 published로 바뀐다.
Status = Literal["draft", "scheduled", "published"]
