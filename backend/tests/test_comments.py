import pytest

from comments.models import ArtworkComment, CommentLike
from tests.test_exhibitions import BASE, new_exhibition, people, published  # noqa: F401
from tests.test_artworks import add_artwork
from tests.test_users import create_user

ARTWORKS = "/api/v1/artworks"
COMMENTS = "/api/v1/comments"


def first_artwork(client, headers, exhibition_id) -> dict:
    return client.get(f"{BASE}/{exhibition_id}/artworks", headers=headers).json()["items"][0]


def write(client, headers, artwork_id, content="필름 색감이 따뜻해요.", parent_id=None, **params):
    body = {"content": content} | ({"parent_id": parent_id} if parent_id is not None else {})
    return client.post(f"{ARTWORKS}/{artwork_id}/comments", headers=headers, json=body, params=params)


def listing(client, headers, artwork_id, **params) -> dict:
    res = client.get(f"{ARTWORKS}/{artwork_id}/comments", headers=headers, params=params)
    assert res.status_code == 200, res.json()
    return res.json()


def replies(client, headers, comment_id) -> dict:
    res = client.get(f"{COMMENTS}/{comment_id}/replies", headers=headers)
    assert res.status_code == 200, res.json()
    return res.json()


@pytest.fixture
def setup(client):
    author, author_headers = create_user(client, "author")
    visitor, visitor_headers = create_user(client, "visitor")
    exhibition = published(client, author_headers)
    artwork = first_artwork(client, author_headers, exhibition["id"])
    return exhibition, artwork, author_headers, visitor, visitor_headers


def test_comment_and_replies(client, setup):
    exhibition, artwork, author_headers, visitor, visitor_headers = setup
    res = write(client, visitor_headers, artwork["id"], content="  이 골목 사진 너무 좋아요.  ")
    assert res.status_code == 201
    top = res.json()
    assert top["content"] == "이 골목 사진 너무 좋아요."
    assert top["author"]["id"] == visitor["id"]
    assert (top["parent_id"], top["is_artist"], top["reply_count"], top["edited_at"]) == (None, False, 0, None)
    assert (top["can_edit"], top["can_delete"], top["is_deleted"]) == (True, True, False)

    artist_reply = write(client, author_headers, artwork["id"], "고마워요!", parent_id=top["id"]).json()
    assert artist_reply["parent_id"] == top["id"] and artist_reply["is_artist"] is True
    # 답글에 답글을 달면 같은 댓글 아래로 붙는다 (한 단계).
    nested = write(client, visitor_headers, artwork["id"], "저도요", parent_id=artist_reply["id"]).json()
    assert nested["parent_id"] == top["id"]
    write(client, visitor_headers, artwork["id"], "두 번째 댓글")

    body = listing(client, {}, artwork["id"])
    assert (body["comment_count"], body["total"]) == (4, 2)
    assert [c["content"] for c in body["items"]] == ["두 번째 댓글", "이 골목 사진 너무 좋아요."]
    assert body["items"][1]["reply_count"] == 2
    thread = replies(client, {}, top["id"])
    assert thread["total"] == 2
    assert [c["content"] for c in thread["items"]] == ["고마워요!", "저도요"]  # 오래된 순

    # 작품 응답의 댓글 수 (10-4)
    assert client.get(f"{ARTWORKS}/{artwork['id']}").json()["comment_count"] == 4


@pytest.mark.parametrize("content", ["", "   ", "가" * 301, "제어\x00문자"])
def test_invalid_content(client, setup, content):
    _, artwork, _, _, visitor_headers = setup
    res = write(client, visitor_headers, artwork["id"], content=content)
    assert res.status_code == 422
    assert [e["field"] for e in res.json()["errors"]] == ["content"]


def test_write_rules(client, setup):
    exhibition, artwork, author_headers, _, visitor_headers = setup
    assert write(client, {}, artwork["id"]).status_code == 401
    assert write(client, visitor_headers, 999).status_code == 404

    # 다른 작품의 댓글에는 답글을 달 수 없다.
    other_artwork = add_artwork(client, author_headers, exhibition["id"])
    other = write(client, visitor_headers, other_artwork["id"]).json()
    res = write(client, visitor_headers, artwork["id"], parent_id=other["id"])
    assert res.status_code == 422 and res.json()["code"] == "COMMENT_NOT_FOUND"
    assert write(client, visitor_headers, artwork["id"], parent_id=999).status_code == 422

    draft_id = new_exhibition(client, author_headers)
    draft_artwork = add_artwork(client, author_headers, draft_id)
    res = write(client, author_headers, draft_artwork["id"])
    assert res.status_code == 422 and res.json()["code"] == "NOT_PUBLISHED"


def test_edit(client, setup):
    _, artwork, author_headers, _, visitor_headers = setup
    comment = write(client, visitor_headers, artwork["id"]).json()
    url = f"{COMMENTS}/{comment['id']}"

    res = client.patch(url, headers=visitor_headers, json={"content": "수정했어요"})
    assert res.status_code == 200
    assert res.json()["content"] == "수정했어요" and res.json()["edited_at"] is not None
    # 남의 댓글은 작가라도 고칠 수 없다.
    assert client.patch(url, headers=author_headers, json={"content": "x"}).status_code == 404
    assert client.patch(url, headers=visitor_headers, json={"content": ""}).status_code == 422
    assert client.patch(f"{COMMENTS}/999", headers=visitor_headers, json={"content": "x"}).status_code == 404


def test_delete_permissions(client, setup):
    _, artwork, author_headers, _, visitor_headers = setup
    _, stranger_headers = create_user(client, "stranger")
    mine = write(client, visitor_headers, artwork["id"]).json()
    theirs = write(client, stranger_headers, artwork["id"]).json()

    assert client.delete(f"{COMMENTS}/{theirs['id']}", headers=visitor_headers).status_code == 404
    assert client.delete(f"{COMMENTS}/{mine['id']}").status_code == 401
    # 작가는 남의 댓글도 지울 수 있다.
    assert all(c["can_delete"] for c in listing(client, author_headers, artwork["id"])["items"])
    assert client.delete(f"{COMMENTS}/{theirs['id']}", headers=author_headers).status_code == 204
    assert client.delete(f"{COMMENTS}/{mine['id']}", headers=visitor_headers).status_code == 204
    assert client.delete(f"{COMMENTS}/{mine['id']}", headers=visitor_headers).status_code == 404
    assert listing(client, {}, artwork["id"]) == {"comment_count": 0, "total": 0, "items": []}


def test_delete_comment_with_replies(client, setup, db):
    _, artwork, author_headers, _, visitor_headers = setup
    top = write(client, visitor_headers, artwork["id"]).json()
    reply = write(client, author_headers, artwork["id"], "답글", parent_id=top["id"]).json()
    client.put(f"{COMMENTS}/{top['id']}/like", headers=author_headers)

    # 답글이 있으면 자리를 남긴다.
    assert client.delete(f"{COMMENTS}/{top['id']}", headers=visitor_headers).status_code == 204
    body = listing(client, {}, artwork["id"])
    assert body["comment_count"] == 1 and body["total"] == 1
    gone = body["items"][0]
    assert (gone["is_deleted"], gone["content"], gone["author"], gone["reply_count"]) == (True, None, None, 1)
    assert db.query(CommentLike).count() == 0
    # 삭제된 댓글은 고치거나, 좋아요하거나, 답글을 달 수 없다.
    assert client.patch(f"{COMMENTS}/{top['id']}", headers=visitor_headers, json={"content": "x"}).status_code == 404
    assert client.put(f"{COMMENTS}/{top['id']}/like", headers=visitor_headers).status_code == 404
    assert write(client, visitor_headers, artwork["id"], parent_id=top["id"]).status_code == 422
    assert replies(client, {}, top["id"])["total"] == 1

    # 마지막 답글을 지우면 빈 자리도 사라진다.
    assert client.delete(f"{COMMENTS}/{reply['id']}", headers=author_headers).status_code == 204
    assert db.query(ArtworkComment).count() == 0


def test_like_and_sort(client, setup):
    _, artwork, author_headers, _, visitor_headers = setup
    first, second, third = (write(client, visitor_headers, artwork["id"], t).json() for t in ("첫", "둘", "셋"))
    url = f"{COMMENTS}/{first['id']}/like"
    assert client.put(url, headers=visitor_headers).json() == {"is_liked": True, "like_count": 1}
    assert client.put(url, headers=visitor_headers).json() == {"is_liked": True, "like_count": 1}
    client.put(url, headers=author_headers)
    client.put(f"{COMMENTS}/{second['id']}/like", headers=author_headers)

    by_likes = listing(client, visitor_headers, artwork["id"], sort="likes")["items"]
    assert [c["id"] for c in by_likes] == [first["id"], second["id"], third["id"]]
    assert [(c["like_count"], c["is_liked"]) for c in by_likes] == [(2, True), (1, False), (0, False)]
    assert [c["id"] for c in listing(client, {}, artwork["id"])["items"]] == [third["id"], second["id"], first["id"]]
    assert client.delete(url, headers=visitor_headers).json() == {"is_liked": False, "like_count": 1}


def test_comments_disabled(client, setup):
    exhibition, artwork, author_headers, _, visitor_headers = setup
    comment = write(client, visitor_headers, artwork["id"]).json()
    res = client.patch(
        f"{BASE}/{exhibition['id']}/settings", headers=author_headers, json={"allow_artwork_comments": False}
    )
    assert res.json()["settings"]["allow_artwork_comments"] is False

    res = write(client, visitor_headers, artwork["id"])
    assert res.status_code == 422 and res.json()["code"] == "COMMENTS_DISABLED"
    assert listing(client, visitor_headers, artwork["id"]) == {"comment_count": 0, "total": 0, "items": []}
    assert client.get(f"{ARTWORKS}/{artwork['id']}", headers=visitor_headers).json()["comment_count"] == 0
    assert client.put(f"{COMMENTS}/{comment['id']}/like", headers=visitor_headers).status_code == 404
    # 작가는 기존 댓글을 본다.
    assert listing(client, author_headers, artwork["id"])["comment_count"] == 1
    assert client.get(f"{ARTWORKS}/{artwork['id']}", headers=author_headers).json()["comment_count"] == 1


def test_default_setting(client):
    _, headers = create_user(client, "author")
    exhibition_id = new_exhibition(client, headers)
    res = client.get(f"{BASE}/{exhibition_id}", headers=headers)
    assert res.json()["settings"]["allow_artwork_comments"] is True


def test_hidden_like_count(client, setup):
    exhibition, artwork, author_headers, _, visitor_headers = setup
    client.patch(f"{BASE}/{exhibition['id']}/settings", headers=author_headers, json={"show_like_count": False})
    comment = write(client, visitor_headers, artwork["id"]).json()
    assert comment["like_count"] is None
    assert client.put(f"{COMMENTS}/{comment['id']}/like", headers=visitor_headers).json()["like_count"] is None
    assert listing(client, author_headers, artwork["id"])["items"][0]["like_count"] == 1


def test_visibility(client, people):  # noqa: F811
    exhibition = published(client, people["author"], visibility="followers")
    artwork = first_artwork(client, people["author"], exhibition["id"])
    comment = write(client, people["follower"], artwork["id"]).json()
    assert write(client, people["stranger"], artwork["id"]).status_code == 404
    assert client.get(f"{ARTWORKS}/{artwork['id']}/comments", headers=people["stranger"]).status_code == 404
    assert client.get(f"{COMMENTS}/{comment['id']}/replies", headers=people["stranger"]).status_code == 404
    assert listing(client, people["follower"], artwork["id"])["comment_count"] == 1


def test_link_exhibition_needs_share_slug(client):
    _, author_headers = create_user(client, "author")
    _, visitor_headers = create_user(client, "visitor")
    exhibition = published(client, author_headers, visibility="link")
    slug = {"share_slug": exhibition["share_slug"]}
    artwork = client.get(f"{BASE}/{exhibition['id']}/artworks", headers=author_headers).json()["items"][0]
    assert write(client, visitor_headers, artwork["id"]).status_code == 404
    comment = write(client, visitor_headers, artwork["id"], **slug).json()
    assert listing(client, {}, artwork["id"], **slug)["comment_count"] == 1
    assert client.put(f"{COMMENTS}/{comment['id']}/like", headers=visitor_headers, params=slug).json()["is_liked"]


def test_deleting_artwork_deletes_comments(client, setup, db):
    exhibition, artwork, author_headers, _, visitor_headers = setup
    extra = add_artwork(client, author_headers, exhibition["id"])  # 마지막 작품은 지울 수 없으므로
    top = write(client, visitor_headers, artwork["id"]).json()
    write(client, author_headers, artwork["id"], "답글", parent_id=top["id"])
    client.put(f"{COMMENTS}/{top['id']}/like", headers=author_headers)
    assert client.delete(f"{ARTWORKS}/{artwork['id']}", headers=author_headers).status_code == 204
    assert db.query(ArtworkComment).count() == 0 and db.query(CommentLike).count() == 0
    assert extra["comment_count"] == 0
