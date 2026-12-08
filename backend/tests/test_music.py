import httpx
import pytest

from core.storage import get_storage
from music import jamendo
from music.models import MusicTrack
from music.sync import sync
from tests.test_users import create_user

TRACKS = "/api/v1/music/tracks"


def jamendo_item(jamendo_id, license_url="http://creativecommons.org/licenses/by/4.0/", **extra):
    return {
        "id": jamendo_id,
        "name": f"Track {jamendo_id}",
        "artist_name": "Artist",
        "duration": 192,
        "license_ccurl": license_url,
        "shareurl": f"https://www.jamendo.com/track/{jamendo_id}",
        "audiodownload": f"https://dl.example/{jamendo_id}.mp3",
        "audiodownload_allowed": True,
        **extra,
    }


@pytest.fixture
def fake_jamendo():
    """Jamendo API와 음원 서버를 흉내 낸다. items를 바꾸면 응답이 바뀐다."""
    state = {"items": {}, "downloads": []}

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.host == "dl.example":
            state["downloads"].append(request.url.path)
            return httpx.Response(200, content=b"ID3 fake mp3")
        item = state["items"].get(request.url.params["id"])
        return httpx.Response(
            200, json={"headers": {"status": "success"}, "results": [item] if item else []}
        )

    state["client"] = httpx.Client(transport=httpx.MockTransport(handler))
    return state


def run_sync(db, fake, catalog):
    return sync(db, fake["client"], "test-client", catalog, log=lambda _: None)


@pytest.mark.parametrize(
    ("url", "expected"),
    [
        ("http://creativecommons.org/licenses/by/4.0/", "CC BY 4.0"),
        ("https://creativecommons.org/licenses/by-sa/3.0/", "CC BY-SA 3.0"),
        ("http://creativecommons.org/licenses/by-nc/3.0/", None),
        ("http://creativecommons.org/licenses/by-nd/4.0/", None),
        ("http://creativecommons.org/licenses/by-nc-sa/3.0/", None),
        ("http://creativecommons.org/licenses/by-nc-nd/2.5/", None),
        ("", None),
    ],
)
def test_only_commercial_friendly_licenses(url, expected):
    assert jamendo.license_name(url) == expected


def test_sync_adds_tracks_and_skips_restricted_ones(db, fake_jamendo):
    fake_jamendo["items"] = {
        "1": jamendo_item("1"),
        "2": jamendo_item("2", "http://creativecommons.org/licenses/by-sa/3.0/"),
        "3": jamendo_item("3", "http://creativecommons.org/licenses/by-nc/3.0/"),
        "4": jamendo_item("4", audiodownload_allowed=False),
    }
    result = run_sync(db, fake_jamendo, {"calm": ["1", "3"], "dreamy": ["2", "4", "999"]})

    assert sorted(result.added) == ["1", "2"]
    assert sorted(result.skipped) == ["3", "4", "999"]
    rows = {t.jamendo_id: t for t in db.query(MusicTrack)}
    assert set(rows) == {"1", "2"}
    assert rows["2"].license_name == "CC BY-SA 3.0"
    assert get_storage().exists("music/1.mp3")
    # 비허용 곡은 받지도 않는다.
    assert sorted(fake_jamendo["downloads"]) == ["/1.mp3", "/2.mp3"]


def test_sync_is_repeatable_and_deactivates_removed_tracks(db, fake_jamendo):
    fake_jamendo["items"] = {i: jamendo_item(i) for i in ("11", "12", "13")}
    run_sync(db, fake_jamendo, {"calm": ["11", "12"], "bright": ["13"]})
    downloads = len(fake_jamendo["downloads"])

    result = run_sync(db, fake_jamendo, {"calm": ["12", "11"]})
    assert result.added == [] and sorted(result.updated) == ["11", "12"]
    assert result.deactivated == ["13"]
    # 이미 받은 파일은 다시 받지 않는다.
    assert len(fake_jamendo["downloads"]) == downloads
    order = {t.jamendo_id: t.sort_order for t in db.query(MusicTrack)}
    assert order["12"] < order["11"]

    run_sync(db, fake_jamendo, {"calm": ["12", "11"], "bright": ["13"]})
    assert db.get(MusicTrack, db.query(MusicTrack).filter_by(jamendo_id="13").one().id).is_active


def test_sync_rejects_unknown_genre(db, fake_jamendo):
    with pytest.raises(ValueError):
        run_sync(db, fake_jamendo, {"rock": ["1"]})


def test_jamendo_error_stops_without_changes(db, fake_jamendo):
    fake_jamendo["items"] = {"21": jamendo_item("21")}
    run_sync(db, fake_jamendo, {"calm": ["21"]})
    failing = httpx.Client(transport=httpx.MockTransport(lambda _: httpx.Response(500)))
    with pytest.raises(jamendo.JamendoError):
        sync(db, failing, "test-client", {"calm": ["21"]}, log=lambda _: None)
    db.rollback()
    # 일시적 오류로 곡이 내려가지 않는다.
    assert db.query(MusicTrack).filter_by(jamendo_id="21").one().is_active


def test_list_tracks_grouped_by_genre(client, db, fake_jamendo):
    fake_jamendo["items"] = {i: jamendo_item(i) for i in ("31", "32", "33", "34")}
    run_sync(db, fake_jamendo, {"classical": ["33"], "calm": ["32", "31"], "dreamy": ["34"]})
    run_sync(db, fake_jamendo, {"classical": ["33"], "calm": ["32", "31"]})  # 34는 내림

    _, headers = create_user(client)
    res = client.get(TRACKS, headers=headers)
    assert res.status_code == 200
    body = res.json()
    assert body["provider"] == "Jamendo"
    # genres.py 순서대로, 곡이 없는 장르(밝은, 몽환적인)는 빠진다.
    assert [(g["code"], g["label"]) for g in body["genres"]] == [
        ("calm", "잔잔한"),
        ("classical", "클래식"),
    ]
    calm = body["genres"][0]["tracks"]
    assert [t["title"] for t in calm] == ["Track 32", "Track 31"]
    assert calm[0] == {
        "id": calm[0]["id"],
        "title": "Track 32",
        "artist": "Artist",
        "duration_seconds": 192,
        "audio_url": "/media/music/32.mp3",
        "license_name": "CC BY 4.0",
        "license_url": "http://creativecommons.org/licenses/by/4.0/",
        "source_url": "https://www.jamendo.com/track/32",
    }
    assert client.get(calm[0]["audio_url"]).content == b"ID3 fake mp3"


def test_list_tracks_requires_login(client):
    assert client.get(TRACKS).status_code == 401
