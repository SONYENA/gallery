from io import BytesIO

import pytest
from PIL import Image

from tests.test_users import create_user

UPLOAD = "/api/v1/uploads/images"
ME = "/api/v1/users/me"


def make_image(fmt="JPEG", size=(40, 20), mode="RGB", **save_options) -> bytes:
    buffer = BytesIO()
    Image.new(mode, size, "white").save(buffer, format=fmt, **save_options)
    return buffer.getvalue()


def upload(client, headers, data, name="photo.jpg", content_type="image/jpeg"):
    return client.post(UPLOAD, headers=headers, files={"file": (name, data, content_type)})


def test_upload_and_serve(client):
    _, headers = create_user(client)
    res = upload(client, headers, make_image())
    assert res.status_code == 201
    body = res.json()
    assert (body["width"], body["height"]) == (40, 20)
    assert body["url"].startswith("/media/images/") and body["url"].endswith(".jpg")

    served = client.get(body["url"])
    assert served.status_code == 200
    assert Image.open(BytesIO(served.content)).format == "JPEG"


def test_strips_location_and_applies_rotation(client):
    _, headers = create_user(client)
    exif = Image.Exif()
    exif[0x0112] = 6  # 휴대폰을 세워서 찍은 사진 (90도 회전 필요)
    exif[0x8825] = {1: "N", 2: (37.0, 34.0, 0.0)}  # GPS 위치
    res = upload(client, headers, make_image(exif=exif.tobytes()))
    assert res.status_code == 201
    # 회전이 적용되어 가로·세로가 바뀐다.
    assert (res.json()["width"], res.json()["height"]) == (20, 40)

    saved = Image.open(BytesIO(client.get(res.json()["url"]).content))
    assert not saved.getexif()
    assert b"Exif" not in saved.info.get("exif", b"")


@pytest.mark.parametrize(
    ("fmt", "ext", "mode"), [("PNG", "png", "RGBA"), ("WEBP", "webp", "RGB")]
)
def test_other_formats(client, fmt, ext, mode):
    _, headers = create_user(client)
    res = upload(client, headers, make_image(fmt, mode=mode), name=f"a.{ext}")
    assert res.status_code == 201
    assert res.json()["url"].endswith(f".{ext}")


@pytest.mark.parametrize(
    ("data", "code"),
    [
        (b"not an image", "INVALID_IMAGE"),
        (make_image("GIF", mode="P"), "UNSUPPORTED_IMAGE"),
        (make_image("PNG", size=(7000, 7000), mode="1"), "IMAGE_TOO_LARGE"),
        (b"\0" * (10 * 1024 * 1024 + 1), "FILE_TOO_LARGE"),
    ],
)
def test_rejects_bad_files(client, data, code):
    _, headers = create_user(client)
    # 파일 이름과 Content-Type은 믿지 않고 내용으로 판단한다.
    res = upload(client, headers, data)
    assert res.status_code == 422
    assert res.json()["code"] == code
    assert res.json()["errors"][0]["field"] == "file"


def test_upload_requires_login(client):
    assert upload(client, {}, make_image()).status_code == 401


def test_set_and_remove_profile_image(client):
    user, headers = create_user(client)
    image = upload(client, headers, make_image()).json()

    res = client.patch(ME, headers=headers, json={"profile_image_id": image["id"]})
    assert res.status_code == 200
    assert res.json()["profile_image_url"] == image["url"]
    profile = client.get(f"/api/v1/users/{user['id']}").json()
    assert profile["profile_image_url"] == image["url"]

    res = client.patch(ME, headers=headers, json={"nickname": "새이름"})
    assert res.json()["profile_image_url"] == image["url"]

    res = client.patch(ME, headers=headers, json={"profile_image_id": None})
    assert res.json()["profile_image_url"] is None


def test_cannot_use_someone_elses_image(client):
    _, owner_headers = create_user(client, "owner")
    _, other_headers = create_user(client, "other")
    image = upload(client, owner_headers, make_image()).json()

    for image_id in (image["id"], 999):
        res = client.patch(ME, headers=other_headers, json={"profile_image_id": image_id})
        assert res.status_code == 422
        assert res.json()["code"] == "IMAGE_NOT_FOUND"
        assert res.json()["errors"][0]["field"] == "profile_image_id"
