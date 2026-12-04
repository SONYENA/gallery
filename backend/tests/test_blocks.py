import pytest

from blocks.models import ExhibitionBlock
from tests.test_artworks import add_artwork
from tests.test_exhibitions import BASE, new_exhibition, people, published  # noqa: F401
from tests.test_users import create_user

ARTWORKS = "/api/v1/artworks"


def get_blocks(client, headers, exhibition_id, **params):
    res = client.get(f"{BASE}/{exhibition_id}/blocks", headers=headers, params=params)
    assert res.status_code == 200, res.json()
    return res.json()


def save(client, headers, exhibition_id, blocks):
    return client.put(f"{BASE}/{exhibition_id}/blocks", headers=headers, json={"blocks": blocks})


def summary(body) -> list:
    out = []
    for b in body["items"]:
        if b["type"] == "artwork":
            out.append(("artwork", b["artwork"]["number"], b["artwork"]["title"]))
        elif b["type"] == "text":
            out.append(("text", b["text"]["style"], b["text"]["content"], b["text"]["align"]))
        else:
            out.append(("divider", b["divider"]["style"]))
    return out


@pytest.fixture
def setup(client):
    _, headers = create_user(client, "author")
    exhibition_id = new_exhibition(client, headers)
    client.patch(f"{BASE}/{exhibition_id}", headers=headers, json={"description": "다시는 돌아오지 않을 여름"})
    a, b, c = (add_artwork(client, headers, exhibition_id, title=t) for t in ("A", "B", "C"))
    return exhibition_id, headers, a, b, c


def test_artworks_become_blocks(client, setup):
    exhibition_id, headers, a, b, c = setup
    body = get_blocks(client, headers, exhibition_id)
    assert body["intro"] == "다시는 돌아오지 않을 여름"
    assert summary(body) == [("artwork", 1, "A"), ("artwork", 2, "B"), ("artwork", 3, "C")]
    artwork = body["items"][0]["artwork"]
    assert artwork["id"] == a["id"] and artwork["image_url"] == a["image"]["url"]
    assert body["items"][0]["text"] is None and body["items"][0]["divider"] is None


def test_save_order_with_text_and_divider(client, setup):
    exhibition_id, headers, a, b, c = setup
    res = save(client, headers, exhibition_id, [
        {"type": "artwork", "artwork_id": c["id"]},
        {"type": "text", "style": "quote", "content": "  **우연히** 걸어 들어간 길\n두 번째 줄  "},
        {"type": "artwork", "artwork_id": a["id"]},
        {"type": "divider"},
        {"type": "text", "content": "[블로그](https://example.com)", "align": "center"},
        {"type": "artwork", "artwork_id": b["id"]},
        {"type": "divider", "style": "space"},
    ])
    assert res.status_code == 200, res.json()
    expected = [
        ("artwork", 1, "C"),
        ("text", "quote", "**우연히** 걸어 들어간 길\n두 번째 줄", "left"),
        ("artwork", 2, "A"),
        ("divider", "line"),
        ("text", "body", "[블로그](https://example.com)", "center"),
        ("artwork", 3, "B"),
        ("divider", "space"),
    ]
    assert summary(res.json()) == expected
    assert summary(get_blocks(client, headers, exhibition_id)) == expected

    # 작품 번호(position)도 바뀐다.
    artworks = client.get(f"{BASE}/{exhibition_id}/artworks", headers=headers).json()["items"]
    assert [(x["title"], x["position"]) for x in artworks] == [("C", 1), ("A", 2), ("B", 3)]


def test_artwork_changes_keep_blocks_in_sync(client, setup):
    exhibition_id, headers, a, b, c = setup
    save(client, headers, exhibition_id, [
        {"type": "artwork", "artwork_id": a["id"]},
        {"type": "text", "content": "글"},
        {"type": "artwork", "artwork_id": b["id"]},
        {"type": "artwork", "artwork_id": c["id"]},
    ])
    # 작품 삭제 → 블록도 사라지고 번호가 당겨진다.
    client.delete(f"{ARTWORKS}/{b['id']}", headers=headers)
    assert summary(get_blocks(client, headers, exhibition_id)) == [
        ("artwork", 1, "A"), ("text", "body", "글", "left"), ("artwork", 2, "C"),
    ]
    # 작품 추가 → 맨 뒤에 붙는다.
    add_artwork(client, headers, exhibition_id, title="D")
    assert summary(get_blocks(client, headers, exhibition_id))[-1] == ("artwork", 3, "D")

    # 불러오기(복사)도 맨 뒤에 붙는다.
    other_id = new_exhibition(client, headers)
    client.post(f"{BASE}/{other_id}/artworks/import", headers=headers, json={"artwork_ids": [a["id"]]})
    assert summary(get_blocks(client, headers, other_id)) == [("artwork", 1, "A")]


@pytest.mark.parametrize(
    "blocks",
    [
        "missing",  # 작품 하나가 빠짐
        "duplicate",  # 같은 작품 두 번
        "foreign",  # 다른 전시의 작품
    ],
)
def test_artworks_must_match(client, setup, blocks):
    exhibition_id, headers, a, b, c = setup
    other = add_artwork(client, headers, new_exhibition(client, headers))
    ids = {
        "missing": [a["id"], b["id"]],
        "duplicate": [a["id"], b["id"], c["id"], a["id"]],
        "foreign": [a["id"], b["id"], c["id"], other["id"]],
    }[blocks]
    res = save(client, headers, exhibition_id, [{"type": "artwork", "artwork_id": i} for i in ids])
    assert res.status_code == 422 and res.json()["code"] == "BLOCKS_ARTWORKS_MISMATCH"
    assert res.json()["errors"][0]["field"] == "blocks"
    # 실패하면 아무것도 바뀌지 않는다.
    assert [x[1] for x in summary(get_blocks(client, headers, exhibition_id))] == [1, 2, 3]


@pytest.mark.parametrize(
    "block",
    [
        {"type": "text", "content": ""},
        {"type": "text", "content": "가" * 501},
        {"type": "text", "content": "[눌러](javascript:alert(1))"},
        {"type": "text", "content": "[x]: javascript:alert(1)"},
        {"type": "text", "content": "<javascript:alert(1)>"},
        {"type": "text", "content": "[눌러](/상대경로)"},
        {"type": "text", "content": "글", "style": "poem"},
        {"type": "text", "content": "글", "align": "right"},
        {"type": "divider", "style": "wave"},
        {"type": "video"},
    ],
)
def test_invalid_blocks(client, setup, block):
    exhibition_id, headers, a, b, c = setup
    artworks = [{"type": "artwork", "artwork_id": x["id"]} for x in (a, b, c)]
    res = save(client, headers, exhibition_id, artworks + [block])
    assert res.status_code == 422, block
    assert res.json()["code"] == "VALIDATION_ERROR"


def test_markdown_allowed(client, setup):
    exhibition_id, headers, a, b, c = setup
    artworks = [{"type": "artwork", "artwork_id": x["id"]} for x in (a, b, c)]
    content = "**굵게** *기울임* [링크](HTTPS://example.com/a?b=1) <3 꼭 보세요"
    res = save(client, headers, exhibition_id, artworks + [{"type": "text", "content": content}])
    assert res.status_code == 200, res.json()


def test_only_owner_can_save(client, people):  # noqa: F811
    exhibition = published(client, people["author"])
    blocks = get_blocks(client, people["stranger"], exhibition["id"])["items"]
    body = [{"type": "artwork", "artwork_id": blocks[0]["artwork"]["id"]}]
    assert save(client, people["stranger"], exhibition["id"], body).status_code == 404
    assert save(client, {}, exhibition["id"], body).status_code == 401
    assert save(client, people["author"], exhibition["id"], body).status_code == 200


def test_blocks_follow_visibility(client, people):  # noqa: F811
    exhibition = published(client, people["author"], visibility="followers")
    url = f"{BASE}/{exhibition['id']}/blocks"
    assert client.get(url, headers=people["follower"]).status_code == 200
    assert client.get(url, headers=people["stranger"]).status_code == 404

    link = published(client, people["author"], visibility="link")
    url = f"{BASE}/{link['id']}/blocks"
    assert client.get(url, headers=people["stranger"]).status_code == 404
    assert client.get(url, params={"share_slug": link["share_slug"]}).status_code == 200


def test_deleting_exhibition_deletes_blocks(client, setup, db):
    exhibition_id, headers, a, b, c = setup
    save(client, headers, exhibition_id, [
        {"type": "artwork", "artwork_id": a["id"]}, {"type": "divider"},
        {"type": "artwork", "artwork_id": b["id"]}, {"type": "artwork", "artwork_id": c["id"]},
    ])
    client.delete(f"{BASE}/{exhibition_id}", headers=headers)
    assert db.query(ExhibitionBlock).count() == 0
