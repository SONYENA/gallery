from dataclasses import dataclass


@dataclass(frozen=True)
class Genre:
    code: str
    label: str
    # 후보 곡을 찾을 때 Jamendo에 보내는 태그
    jamendo_tags: str


# 순서대로 화면에 보여준다. 장르를 추가하려면 여기와 catalog.json에 함께 추가한다.
GENRES = [
    Genre("calm", "잔잔한", "piano relaxing"),
    Genre("bright", "밝은", "acoustic happy"),
    Genre("dreamy", "몽환적인", "ambient"),
    Genre("classical", "클래식", "classical"),
]
GENRES_BY_CODE = {genre.code: genre for genre in GENRES}
