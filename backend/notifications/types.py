from typing import Literal

# 알림 종류 → 화면 15의 필터 칩
CATEGORY_BY_TYPE = {
    "exhibition_opened": "exhibition",  # mina님의 전시 도시의 빛이 오픈했어요
    "exhibition_opening_soon": "exhibition",  # jun님의 전시 오픈이 D-1 남았어요
    "exhibition_like": "like",  # sumin님이 내 전시를 좋아해요
    "artwork_like": "like",  # soo님 외 3명이 작품을 좋아해요
    "guestbook": "guestbook",  # hyeon님이 방명록을 남겼어요 "사진 너무 좋아요!"
    "artwork_comment": "comment",  # ○○님이 작품에 댓글을 남겼어요 "..."
    "comment_reply": "comment",  # ○○님이 내 댓글에 답글을 남겼어요 "..."
    "follow": "follow",  # jiwoo님이 나를 이웃으로 추가했어요
}
NotificationType = Literal[
    "exhibition_opened",
    "exhibition_opening_soon",
    "exhibition_like",
    "artwork_like",
    "guestbook",
    "artwork_comment",
    "comment_reply",
    "follow",
]
# 화면 15 필터 칩 순서: 전체 · exhibition 전시 · comment 댓글 · like 좋아요 · guestbook 방명록 · follow 이웃
Category = Literal["exhibition", "like", "guestbook", "follow", "comment"]
TYPES_BY_CATEGORY = {
    category: [t for t, c in CATEGORY_BY_TYPE.items() if c == category]
    for category in set(CATEGORY_BY_TYPE.values())
}
