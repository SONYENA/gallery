from datetime import UTC, date, datetime, timedelta

from exhibitions.models import Exhibition
from likes.models import ExhibitionLike
from tests.test_exhibitions import BASE, new_exhibition, published
from tests.test_users import create_user

API = "/api/v1"


def like(client, headers, exhibition_id):
    assert client.put(f"{BASE}/{exhibition_id}/like", headers=headers).status_code == 200


def make_old_likes(db, exhibition_id):
    for row in db.query(ExhibitionLike).filter_by(exhibition_id=exhibition_id):
        row.created_at = datetime.now(UTC) - timedelta(days=8)
    db.commit()


def ids(items) -> list[int]:
    return [e["id"] for e in items]


def fans(client, n):
    return [create_user(client, f"fan{i:02d}")[1] for i in range(n)]


def test_only_public_open_exhibitions(client, db):
    _, headers = create_user(client, "author")
    public = published(client, headers)
    for visibility in ("followers", "link", "private"):
        published(client, headers, visibility=visibility)
    new_exhibition(client, headers)  # 임시저장
    closed = published(client, headers)
    db.get(Exhibition, closed["id"]).end_date = date(2020, 1, 1)
    db.commit()

    body = client.get(f"{API}/exhibitions").json()
    assert body["total"] == 1 and ids(body["items"]) == [public["id"]]
    home = client.get(f"{API}/home").json()
    assert home["featured"]["id"] == public["id"] and home["popular"] == []


def test_popular_uses_last_7_days(client, db):
    _, headers = create_user(client, "author")
    old_star, rising, quiet = (published(client, headers) for _ in range(3))
    people = fans(client, 3)
    for h in people:  # old_star: 좋아요 3개, 모두 8일 전
        like(client, h, old_star["id"])
    make_old_likes(db, old_star["id"])
    for h in people[:2]:  # rising: 최근 좋아요 2개
        like(client, h, rising["id"])

    popular = client.get(f"{API}/exhibitions", params={"sort": "popular"}).json()["items"]
    # 최근 7일 좋아요 → 전체 좋아요 → 최근 발행 순
    assert ids(popular) == [rising["id"], old_star["id"], quiet["id"]]
    assert [e["like_count"] for e in popular] == [2, 3, 0]

    home = client.get(f"{API}/home").json()
    assert home["featured"]["id"] == rising["id"]
    assert ids(home["popular"]) == [old_star["id"], quiet["id"]]  # 추천 전시는 빼고

    latest = client.get(f"{API}/exhibitions", params={"sort": "latest"}).json()["items"]
    assert ids(latest) == [quiet["id"], rising["id"], old_star["id"]]


def test_category_filter_and_paging(client):
    _, headers = create_user(client, "author")
    travel = [published(client, headers) for _ in range(3)]  # make_ready는 travel
    daily = published(client, headers)
    client.patch(f"{BASE}/{daily['id']}", headers=headers, json={"category": "daily"})

    body = client.get(f"{API}/exhibitions", params={"category": "daily"}).json()
    assert body["total"] == 1 and ids(body["items"]) == [daily["id"]]
    page = client.get(f"{API}/exhibitions", params={"category": "travel", "sort": "latest", "limit": 2, "offset": 1}).json()
    assert page["total"] == 3 and ids(page["items"]) == [travel[1]["id"], travel[0]["id"]]
    assert client.get(f"{API}/exhibitions", params={"category": "food"}).status_code == 422
    assert client.get(f"{API}/exhibitions", params={"sort": "views"}).status_code == 422


def test_card_fields(client):
    author, headers = create_user(client, "author")
    exhibition = published(client, headers)
    card = client.get(f"{API}/exhibitions").json()["items"][0]
    assert card["title"] == "스물셋의 여름" and card["category"] == "travel"
    assert card["cover_image_url"] == exhibition["cover_image_url"]
    assert card["owner"]["id"] == author["id"] and card["published_at"] is not None


def test_hidden_like_count(client):
    _, author_headers = create_user(client, "author")
    _, viewer_headers = create_user(client, "viewer")
    exhibition = published(client, author_headers, show_like_count=False)
    like(client, viewer_headers, exhibition["id"])
    assert client.get(f"{API}/exhibitions", headers=viewer_headers).json()["items"][0]["like_count"] is None
    assert client.get(f"{API}/home", headers=author_headers).json()["featured"]["like_count"] == 1


def test_empty_home(client):
    assert client.get(f"{API}/home").json() == {"featured": None, "popular": [], "upcoming": []}


def test_categories(client, db):
    _, headers = create_user(client, "author")
    first, second = published(client, headers), published(client, headers)
    _, fan = create_user(client, "fan01")
    like(client, fan, second["id"])

    items = client.get(f"{API}/categories").json()["items"]
    assert [c["code"] for c in items] == ["travel", "daily", "landscape", "portrait", "film", "music", "art", "etc"]
    assert items[0]["label"] == "여행" and items[6]["label"] == "전시·예술"
    travel = items[0]
    assert travel["exhibition_count"] == 2
    assert travel["cover_image_url"] == second["cover_image_url"]  # 가장 인기 있는 전시의 표지
    assert items[1] == {"code": "daily", "label": "일상", "cover_image_url": None, "exhibition_count": 0}


# ---------- 오픈 예정 전시 (04) ----------


def test_upcoming(client, db):
    from tests.test_opening import ready_exhibition, schedule

    author, headers = create_user(client, "author")
    _, fan = create_user(client, "fan01")
    now = datetime.now(UTC)
    later = ready_exhibition(client, headers)
    schedule(client, headers, later, now + timedelta(days=5))
    sooner = ready_exhibition(client, headers)
    schedule(client, headers, sooner, now + timedelta(days=3))
    client.put(f"{BASE}/{sooner}/open-alert", headers=fan)
    # 목록에 나오면 안 되는 것: 포스터 비공개, 이웃 공개, 바로 발행한 전시
    hidden = ready_exhibition(client, headers)
    schedule(client, headers, hidden, now + timedelta(days=1), show_poster_before_open=False)
    followers = ready_exhibition(client, headers, visibility="followers")
    schedule(client, headers, followers, now + timedelta(days=1))
    published(client, headers)

    upcoming = client.get(f"{API}/home").json()["upcoming"]
    assert [e["id"] for e in upcoming] == [sooner, later]  # 오픈이 가까운 순
    first = upcoming[0]
    assert first["waiting_count"] == 1 and first["owner"]["id"] == author["id"]
    assert first["title"] == "스물셋의 여름" and first["cover_image_url"]
    assert datetime.fromisoformat(first["opens_at"]) > now
    # 오픈 예정 전시는 인기 목록에는 없다.
    assert sooner not in [e["id"] for e in client.get(f"{API}/home").json()["popular"]]
