import pytest

from notifications.service import _subject_particle
from tests.test_exhibitions import BASE, published
from tests.test_users import create_user

API = "/api/v1"
NOTIFICATIONS = f"{API}/notifications"


def items(client, headers, **params) -> list[dict]:
    res = client.get(NOTIFICATIONS, headers=headers, params=params)
    assert res.status_code == 200, res.json()
    return res.json()["items"]


def messages(client, headers, **params) -> list[str]:
    return [n["message"] for n in items(client, headers, **params)]


def unread(client, headers) -> int:
    return client.get(f"{NOTIFICATIONS}/unread-count", headers=headers).json()["unread_count"]


@pytest.fixture
def setup(client):
    author, author_headers = create_user(client, "author")
    fan, fan_headers = create_user(client, "fan01")
    exhibition = published(client, author_headers)
    artwork = client.get(f"{BASE}/{exhibition['id']}/artworks", headers=author_headers).json()["items"][0]
    return author, author_headers, fan, fan_headers, exhibition, artwork


def test_follow(client):
    author, author_headers = create_user(client, "author")
    _, fan = create_user(client, "fan01")
    for _ in range(3):  # 추가·취소를 반복해도 한 번만
        client.put(f"{API}/users/{author['id']}/follow", headers=fan)
        client.delete(f"{API}/users/{author['id']}/follow", headers=fan)
    [n] = items(client, author_headers)
    assert n["message"] == "fan01님이 나를 이웃으로 추가했어요"
    assert (n["type"], n["category"], n["actor"]["username"], n["is_read"]) == ("follow", "follow", "fan01", False)
    assert n["exhibition"] is None and n["others_count"] == 0


def test_exhibition_likes_are_grouped(client, setup):
    author, author_headers, _, fan_headers, exhibition, _ = setup
    fans = [fan_headers] + [create_user(client, f"fan0{i}")[1] for i in range(2, 5)]
    for headers in fans:
        client.put(f"{BASE}/{exhibition['id']}/like", headers=headers)
    client.put(f"{BASE}/{exhibition['id']}/like", headers=author_headers)  # 내 좋아요는 알리지 않음

    [n] = items(client, author_headers)
    assert n["message"] == "fan04님 외 3명이 내 전시를 좋아해요"
    assert (n["category"], n["others_count"], n["actor"]["username"]) == ("like", 3, "fan04")
    assert n["exhibition"]["id"] == exhibition["id"] and n["exhibition"]["title"] == "스물셋의 여름"

    # 읽은 뒤의 좋아요는 새 알림으로
    client.post(f"{NOTIFICATIONS}/read-all", headers=author_headers)
    _, late = create_user(client, "late01")
    client.put(f"{BASE}/{exhibition['id']}/like", headers=late)
    assert messages(client, author_headers) == ["late01님이 내 전시를 좋아해요", "fan04님 외 3명이 내 전시를 좋아해요"]


def test_artwork_like(client, setup):
    _, author_headers, _, fan_headers, _, artwork = setup
    client.put(f"{API}/artworks/{artwork['id']}/like", headers=fan_headers)
    client.delete(f"{API}/artworks/{artwork['id']}/like", headers=fan_headers)
    client.put(f"{API}/artworks/{artwork['id']}/like", headers=fan_headers)  # 같은 사람이 다시 → 늘지 않음
    [n] = items(client, author_headers)
    assert n["message"] == "fan01님이 작품을 좋아해요"
    assert n["artwork"]["id"] == artwork["id"] and n["artwork"]["image_url"]


def test_guestbook(client, setup):
    _, author_headers, _, fan_headers, exhibition, _ = setup
    client.post(f"{BASE}/{exhibition['id']}/guestbook", headers=fan_headers, json={"content": "사진 너무 좋아요!"})
    client.post(f"{BASE}/{exhibition['id']}/guestbook", headers=author_headers, json={"content": "고마워요"})
    long = "아주 " * 30
    client.post(f"{BASE}/{exhibition['id']}/guestbook", headers=fan_headers, json={"content": long})
    ns = items(client, author_headers)
    assert [n["message"] for n in ns][1] == 'fan01님이 방명록을 남겼어요 "사진 너무 좋아요!"'
    assert ns[0]["preview"].endswith("…") and len(ns[0]["preview"]) == 31
    assert all(n["category"] == "guestbook" for n in ns)


def test_comments_and_replies(client, setup):
    _, author_headers, fan, fan_headers, _, artwork = setup
    _, other_headers = create_user(client, "other1")
    url = f"{API}/artworks/{artwork['id']}/comments"
    top = client.post(url, headers=fan_headers, json={"content": "골목이\n좋아요"}).json()
    # 작가가 답글 → 댓글 쓴 사람에게
    client.post(url, headers=author_headers, json={"content": "고마워요!", "parent_id": top["id"]})
    # 다른 사람이 답글 → 댓글 쓴 사람에게
    client.post(url, headers=other_headers, json={"content": "저도요", "parent_id": top["id"]})
    # 내 댓글에 내가 답글 → 알림 없음
    client.post(url, headers=fan_headers, json={"content": "ㅎㅎ", "parent_id": top["id"]})

    assert messages(client, author_headers) == ['fan01님이 작품에 댓글을 남겼어요 "골목이 좋아요"']
    assert messages(client, fan_headers) == [
        'other1님이 내 댓글에 답글을 남겼어요 "저도요"',
        'author님이 내 댓글에 답글을 남겼어요 "고마워요!"',
    ]
    assert items(client, fan_headers)[0]["category"] == "comment"
    # 화면 15 "댓글" 칩
    client.put(f"{API}/artworks/{artwork['id']}/like", headers=fan_headers)
    assert [n["type"] for n in items(client, author_headers, category="comment")] == ["artwork_comment"]
    assert [n["type"] for n in items(client, fan_headers, category="comment")] == ["comment_reply", "comment_reply"]
    assert [n["type"] for n in items(client, author_headers)] == ["artwork_like", "artwork_comment"]


def test_filters_and_read(client, setup):
    author, author_headers, _, fan_headers, exhibition, artwork = setup
    client.put(f"{API}/users/{author['id']}/follow", headers=fan_headers)
    client.put(f"{BASE}/{exhibition['id']}/like", headers=fan_headers)
    client.post(f"{BASE}/{exhibition['id']}/guestbook", headers=fan_headers, json={"content": "좋아요"})

    assert unread(client, author_headers) == 3
    assert [n["type"] for n in items(client, author_headers, category="like")] == ["exhibition_like"]
    assert [n["type"] for n in items(client, author_headers, category="follow")] == ["follow"]
    assert items(client, author_headers, category="exhibition") == []
    assert client.get(NOTIFICATIONS, headers=author_headers, params={"category": "spam"}).status_code == 422

    # 종류별 모두 읽음
    client.post(f"{NOTIFICATIONS}/read-all", headers=author_headers, params={"category": "like"})
    assert unread(client, author_headers) == 2
    # 하나 읽음
    guestbook = items(client, author_headers, category="guestbook")[0]
    assert client.post(f"{NOTIFICATIONS}/{guestbook['id']}/read", headers=author_headers).status_code == 204
    assert unread(client, author_headers) == 1
    # 남의 알림은 읽을 수 없다.
    assert client.post(f"{NOTIFICATIONS}/{guestbook['id']}/read", headers=fan_headers).status_code == 404
    assert client.post(f"{NOTIFICATIONS}/999/read", headers=author_headers).status_code == 404
    # 전부 읽음
    assert client.post(f"{NOTIFICATIONS}/read-all", headers=author_headers).status_code == 204
    body = client.get(NOTIFICATIONS, headers=author_headers).json()
    assert body["unread_count"] == 0 and body["total"] == 3 and all(n["is_read"] for n in body["items"])


def test_login_required(client):
    assert client.get(NOTIFICATIONS).status_code == 401
    assert client.get(f"{NOTIFICATIONS}/unread-count").status_code == 401
    assert client.post(f"{NOTIFICATIONS}/read-all").status_code == 401


def test_deleting_exhibition_removes_its_notifications(client, setup):
    _, author_headers, _, fan_headers, exhibition, _ = setup
    client.put(f"{BASE}/{exhibition['id']}/like", headers=fan_headers)
    client.delete(f"{BASE}/{exhibition['id']}", headers=author_headers)
    assert items(client, author_headers) == []


@pytest.mark.parametrize(
    ("word", "particle"),
    [("스물셋의 여름", "이"), ("도시의 빛", "이"), ("바다", "가"), ("Summer", "이(가)"), ("", "이(가)")],
)
def test_subject_particle(word, particle):
    assert _subject_particle(word) == particle
