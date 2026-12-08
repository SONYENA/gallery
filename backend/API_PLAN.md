# Gallery 백엔드 API 계획

기준 디자인: Figma "제목 없음" (2026-12-02 확인, 화면 37개)

- 모든 경로 앞에 `/api/v1`이 붙습니다.
- 인증: 🌐 누구나 · 🔑 로그인 필요 · 👤 본인(작성자)만
- 상태: ✅ 완료 · 🟡 일부 완료 · ⬜ 예정 · ❓ 결정 필요

## 진행 순서

| 순서 | 앱 | 상태 |
|---|---|---|
| 0 | `core` 보강 (Alembic) | ✅ |
| 1 | `signup`, `login` | ✅ |
| 2 | `users` 확장 | ✅ |
| 3 | `uploads`, `places`, `music` | ✅ |
| 4 | `exhibitions` ✅, `artworks` ✅, `blocks` ✅ | ✅ |
| 5 | `follows` ✅, `likes` ✅, `guestbook` ✅, `comments` ✅, `home` ✅ | ✅ |
| 6 | 오픈 예약 (E3, E4) ✅, `notifications` (15) ✅, 실시간 관람자 수 (10-1) ✅ | ✅ |
| 7 | `search` ✅, `recommendations` ✅ | ✅ |

`follows`는 5단계에 있지만, 4단계에서 "이웃 공개" 권한을 검사할 때 필요합니다. 그래서 테이블은 4단계에서 먼저 만듭니다.

---

## signup ✅ (화면 2)

| 메서드 | 경로 | 인증 | 설명 |
|---|---|---|---|
| POST | `/signup` | 🌐 | 아이디, 비밀번호, 비밀번호 확인 |

## login ✅ (화면 3)

| 메서드 | 경로 | 인증 | 설명 |
|---|---|---|---|
| POST | `/login` | 🌐 | 아이디 또는 이메일로 로그인. access_token(30분)과 refresh_token(30일) 발급 |
| POST | `/login/refresh` | 🌐 | refresh_token으로 새 토큰 받기 (로그인 유지) ✅ |
| POST | `/logout` | 🌐 | refresh_token 무효화 ✅ |

**프론트엔드 처리 방법**
- API가 `401`을 돌려주면 `/login/refresh`로 새 토큰을 받고, 원래 요청을 다시 보냅니다.
- refresh_token은 한 번 쓰면 바뀝니다. 응답의 새 refresh_token으로 꼭 바꿔 저장해야 합니다.
- ⚠️ **재발급 요청은 한 번에 하나만** 보내야 합니다. 여러 요청이 동시에 만료됐을 때 같은 refresh_token으로 재발급을 여러 번 보내면, 유출로 판단해 **모든 기기에서 로그아웃**됩니다. 첫 재발급이 끝날 때까지 다른 요청은 기다리게 해 주세요.
- `/login/refresh`도 `401`이면 로그인 화면으로 보냅니다.
- 로그아웃할 때는 `/logout`을 호출하고, 앱에 저장한 두 토큰을 지웁니다.

## users ✅ (화면 13, 14, C1)

| 메서드 | 경로 | 인증 | 설명 |
|---|---|---|---|
| GET | `/users/me` | 🔑 | 내 정보 ✅. 이웃 수, 전시회 수(임시저장 포함), 작품 수 (C1 "전시회 3 · 작품 23") |
| PATCH | `/users/me` | 🔑 | 닉네임, 한 줄 소개, 프로필 사진 ✅ (14) |
| GET | `/users/{id}` | 🌐 | 작가 프로필 ✅. 전시회 수(내가 볼 수 있는 것), 이웃 수, 나를 추가한 이웃 수, 내가 이웃 추가했는지 (13, 10-1) |
| GET | `/users/{id}/exhibitions?exclude_exhibition_id=&limit=&offset=` | 🌐 | 작가의 전시회 중 내가 볼 수 있는 것, 최근 발행 순 ✅ (13, 10-3 "다른 전시회") |

- 닉네임: 1~20자, 다른 사람과 같아도 됨. 가입할 때 아이디로 채워짐
- 한 줄 소개: 50자 이하, 줄바꿈 불가. 빈 값을 보내면 삭제
- 다른 사람의 프로필에는 이메일과 가입일을 보여주지 않음
- 프로필 사진: `profile_image_id`에 업로드한 이미지 id를 보내고, `null`이면 삭제. 본인이 올린 이미지만 쓸 수 있음
- 프로필 사진이 없으면 앱이 이니셜을 보여줍니다 (C8).
- 작가 전시 목록·전시 수는 다른 사람에게 발행한 전체 공개(이웃이면 이웃 공개 포함) 전시 중 기간이 끝나 자동 비공개되지 않은 것만 셉니다. 링크 공개·나만 보기·임시저장은 빠집니다. 작가 본인에게는 발행한 전시를 모두 보여줍니다.
- 작가 전시 목록 항목: id, 제목, 카테고리, 표지, 기간, 좋아요 수('좋아요 수 표시'가 꺼져 있으면 본인 외 null), 발행 시각

## uploads ✅ (화면 C2, D2, 14)

| 메서드 | 경로 | 인증 | 설명 |
|---|---|---|---|
| POST | `/uploads/images` | 🔑 | 이미지 업로드(multipart, 필드 이름 `file`). `id`, `url`, 가로·세로 크기 반환 |

- 다른 API에는 받은 `id`만 넘깁니다 (대표 이미지, 작품 사진, 프로필 사진).
- JPG·PNG·WEBP, 10MB 이하, 4천만 화소 이하. 확장자가 아니라 파일 내용으로 판단
- 사진의 위치 정보(EXIF)는 지우고 저장. 회전 정보는 미리 적용하고, 색 프로필은 유지
- `url`은 `/media/...` 형태의 상대 주소. 배포할 때 `MEDIA_BASE_URL`을 전체 주소로 설정
- 개발 중에는 `backend/media/` 폴더에 저장하고, 배포할 때 S3 같은 외부 저장소로 바꿉니다.
- 추후: 목록 화면용 작은 썸네일, 어디에도 쓰이지 않는 이미지 정리

## places ✅ (화면 C2-2, 11)

| 메서드 | 경로 | 인증 | 설명 |
|---|---|---|---|
| GET | `/places/search?q=` | 🔑 | 카카오 키워드 검색을 대신 호출. id, 이름, 업종, 도로명·지번 주소, 위도·경도, 카카오맵 링크 반환 (최대 15개) |

- 카카오 지도를 쓰기로 결정 (2026-12-02, 네이버에서 변경).
- 서버가 카카오 로컬 REST API를 대신 호출합니다. REST API 키는 앱에 넣으면 안 되기 때문입니다.
  - 프론트가 카카오 지도 JS SDK의 장소 검색을 직접 쓰기로 하면 이 앱은 필요 없습니다. 이 경우에도 고른 장소를 저장하는 것은 백엔드 몫입니다.
- 필요한 것: 카카오 개발자센터 > 내 애플리케이션 > 앱 키 > **REST API 키** → `.env`의 `KAKAO_REST_API_KEY`
- 키가 없으면 `503 PLACE_SEARCH_UNAVAILABLE`, 카카오 쪽 오류(키 오류, 호출 한도 초과, 시간 초과)는 `502 PLACE_SEARCH_FAILED`
- 검색 결과는 저장하지 않습니다. 고른 장소는 전시회 기본 정보(`PATCH /exhibitions/{id}`)에 이름·주소·좌표·카카오맵 링크로 저장합니다.
- 화면 11의 "네이버 지도에서 보기"는 "카카오맵에서 보기"로 바뀌어야 합니다 (디자인 수정 필요). 링크는 `map_url`을 씁니다.

## music ✅ (화면 C4, C4-2, 10) — 16곡 (장르별 4곡), 직접 듣고 확정 필요

| 메서드 | 경로 | 인증 | 설명 |
|---|---|---|---|
| GET | `/music/tracks` | 🔑 | 장르별 배경음악 목록. 곡마다 제목, 아티스트, 길이(초), 재생 주소, 라이선스, 원곡 링크 |

- 장르: 잔잔한(calm), 밝은(bright), 몽환적인(dreamy), 클래식(classical). 장르마다 3~4곡 (`music/genres.py`)
- "음악 없음"은 곡이 아니라 선택 안 함(`null`). 고른 곡과 "관람 시 자동 재생" 여부는 `exhibitions`에 저장
- **라이선스:** CC BY, CC BY-SA만 허용 (상업적 이용·편집 가능). NC(비영리), ND(변경 금지)는 자동으로 제외
- **저작자 표시 필수:** 곡이 재생되는 화면(관람 플레이어)에 곡 제목, 아티스트, 라이선스를 표시해야 함 → 디자인에 추가 필요
- 음원은 Jamendo에서 받아 우리 저장소(`media/music/`)에 둡니다. 원곡이 내려가도 전시회 음악이 깨지지 않습니다.

**곡 관리 방법** (backend 폴더에서, `.env`에 `JAMENDO_CLIENT_ID` 필요)
1. `python -m music.search calm`: 쓸 수 있는 후보 곡 보기
2. `music/catalog.json`에 장르별로 고른 곡 id 적기 (적은 순서 = 화면 순서)
3. `python -m music.sync`: 음원을 받아 DB에 반영. 목록에서 뺀 곡은 "사용 안 함"
- 배포 서버에서도 `python -m music.sync`를 한 번 실행해야 합니다 (음원 파일은 Git에 올리지 않음).

## exhibitions ✅ (화면 C1~C7, C5, D5~D7, 9, 10, 11)

| 메서드 | 경로 | 인증 | 설명 |
|---|---|---|---|
| POST | `/exhibitions` | 🔑 | 임시저장으로 생성. 비어 있는 항목이 있어도 저장됨 |
| PATCH | `/exhibitions/{id}` | 👤 | 기본 정보: 제목, 부제목, 카테고리, 대표 이미지, 기간, 장소, 소개 (C2) |
| PATCH | `/exhibitions/{id}/design` | 👤 | 테마, 배경색, 강조색, 글꼴, 표지 스타일, 배경음악 (C3, C4). 레이아웃은 선택 |
| PATCH | `/exhibitions/{id}/settings` | 👤 | 공개 범위 4종, 방명록 허용, 좋아요 수 표시, 저장·공유 허용, 기간 종료 시 자동 비공개 (D6) |
| GET | `/exhibitions/{id}/publish-check` | 👤 | 발행 전 확인: 기본 정보, 전시관 꾸미기, 작품 1점 이상 + 작품 수 (D6) |
| POST | `/exhibitions/{id}/publish` | 👤 | 필수 항목 검사 후 발행, 공유 링크 생성 (D7) |
| DELETE | `/exhibitions/{id}` | 👤 | 전시회 삭제 (C5) |
| GET | `/users/me/exhibitions?status=` | 🔑 | 내 전시회 목록과 전체·공개·임시저장 개수 (C1). 카드마다 작품 수·조회수·좋아요 수 |
| GET | `/exhibitions/{id}` | 🌐 | 상세. 공개 범위를 검사. `stats`에 조회수·좋아요 수·내 좋아요 여부 (9, C5). 호출하면 조회수 +1 |
| GET | `/e/{slug}` | 🌐 | 공유 링크로 조회 (D7) |

**공개 범위:** 전체 공개, 이웃 공개, 링크 공개, 나만 보기

| | 검색·목록 | 상세 조회 |
|---|---|---|
| 전체 공개 | 나옴 | 누구나 |
| 이웃 공개 | 안 나옴 | 작가를 이웃으로 추가한 사람 |
| 링크 공개 | 안 나옴 | 링크를 아는 사람 |
| 나만 보기 | 안 나옴 | 작가 본인 |

작가 본인은 항상 볼 수 있습니다. "기간 종료 시 자동 비공개"는 예약 작업을 따로 두지 않고, 조회할 때 종료일(한국 날짜)을 확인해서 처리합니다.

- 볼 권한이 없으면 403이 아니라 **404**로 응답합니다 (비공개 전시가 있다는 사실도 숨김).
- 로그인하지 않아도 되는 조회 API에 만료된 토큰을 보내면 401입니다. 앱은 토큰을 재발급받은 뒤 다시 요청해야 합니다.
- **발행 필수 항목:** 제목, 카테고리, 대표 이미지, 테마, 작품 1점 이상. (레이아웃은 C3 디자인에서 빠져 필수가 아님. 보내면 저장만 함) 빠지면 422 `EXHIBITION_NOT_READY`와 함께 `errors`에 빠진 항목을 모두 알려줍니다. 발행 후에는 필수 항목을 비울 수 없습니다.
- **코드 값:** 카테고리 `travel` 여행 · `daily` 일상 · `landscape` 풍경 · `portrait` 인물 · `film` 필름사진 · `music` 음악 · `art` 전시·예술 · `etc` 기타 / 테마 `modern_white` · `warm_beige` · `dark_gallery` · `classic_wood` / 레이아웃 `wall` · `grid` · `slide` / 글꼴 `serif` 명조 · `sans` 고딕 / 표지 `image_full` · `image_title` · `title_only` / 공개 범위 `public` · `followers` · `link` · `private`
- 장소는 `GET /places/search` 결과 항목을 그대로 `place`에 보내면 됩니다.

## 오픈 예약 ✅ (화면 E3, E4, D6 "또는 오픈 예약하기") — `exhibitions` 안에 있음

| 메서드 | 경로 | 인증 | 설명 |
|---|---|---|---|
| POST | `/exhibitions/{id}/schedule` | 👤 | 오픈 예약 (E4). 다시 보내면 시각·옵션 변경 |
| DELETE | `/exhibitions/{id}/schedule` | 👤 | 예약 취소 → 임시저장 |
| POST | `/exhibitions/{id}/publish` | 👤 | 바로 발행. 예약 중이던 전시는 지금 열리고 오픈 알림이 감 |
| PUT / DELETE | `/exhibitions/{id}/open-alert` | 🔑 | 오픈 알림 받기 / 취소 (E3) |

- 요청: `{opens_at, notify_followers, show_poster_before_open, show_live_viewers}`. `opens_at`은 시간대를 붙여 보냅니다 (`2026-12-20T18:00:00+09:00`). 시간대가 없으면 한국 시간으로 봅니다. 1분 뒤 ~ 1년 안.
- 발행 조건(필수 항목, 작품 1점)은 바로 발행과 같습니다.
- 예약하면 `status: "scheduled"`, 정한 시각이 되면 서버가 자동으로 `published`로 바꿉니다 (30초마다 확인).
- 오픈 전 (E3): `show_poster_before_open`이면 전시회 상세(`GET /exhibitions/{id}`, `/e/{slug}`)만 볼 수 있습니다. 응답의 `opening`에 오픈 일시, 기다리는 사람 수(`waiting_count`), 내가 신청했는지(`is_waiting`)가 있고, `artwork_count`로 "작품 12점"을 보여줍니다. 작품·전시 구성·방명록·댓글·좋아요는 오픈 후에 열립니다. 홈·작가 목록에도 오픈 후에 나옵니다.
- 알림: 오픈 하루 전에 신청한 사람에게 "D-1", 오픈 때 신청한 사람 + (`notify_followers`면) 이웃에게 "오픈했어요". 예약이 24시간도 안 남았으면 D-1 알림은 건너뜁니다.
- `show_live_viewers`는 공개 설정(`settings`)에도 있습니다. 실시간 관람자 수는 아래 "실시간 관람자 수" 참고.
- 내 전시회 목록 개수에 `scheduled`가 추가됐고, `?status=scheduled`로 거를 수 있습니다.

## artworks ✅ (화면 D1~D3, D4-2, 10-4)

| 메서드 | 경로 | 인증 | 설명 |
|---|---|---|---|
| GET | `/exhibitions/{id}/artworks` | 🌐 | 작품 목록 (D1, C5) |
| POST | `/exhibitions/{id}/artworks` | 👤 | 작품 추가: 사진, 제목, 설명, 제작 연도, 기법·재료, 크기(cm), 태그 (D2 "한 점씩 자세히 추가") |
| POST | `/exhibitions/{id}/artworks/bulk` | 👤 | 사진 여러 장 한번에 추가 (D1). 사진마다 제목 없는 작품 생성, 한 번에 30장 |
| PATCH | `/exhibitions/{id}/artworks/style` | 👤 | 모든 작품 스타일 한번에 바꾸기 (D1). 보낸 항목만 모든 작품에 적용 |
| GET | `/artworks/{id}` | 🌐 | 작품 상세, 좋아요 수 (10-4) |
| PATCH | `/artworks/{id}` | 👤 | 작품 정보 수정 (D1 카드에서 제목·설명·연도·기법 바로 수정) |
| PATCH | `/artworks/{id}/style` | 👤 | 액자, 매트 여백, 캡션 위치, 작품 크기, 스포트라이트 (D3) |
| DELETE | `/artworks/{id}` | 👤 | 작품 삭제 |
| GET | `/users/me/artworks` | 🔑 | 다른 전시회 작품 목록 (D4-2 "내 작품 불러오기") |
| POST | `/exhibitions/{id}/artworks/import` | 👤 | 다른 전시회 작품 가져오기 (복사) |

**가져오기 방식: 복사로 결정 (2026-12-03).** 불러오면 작품이 새로 하나 만들어지고, 원본과 따로 수정·꾸미기·좋아요가 관리됩니다. 사진 파일은 같은 것을 써서 용량이 늘지 않습니다.

- 작품 정보: 사진(필수), 제목(선택, 60자), 설명(1000자), 제작 연도, 기법·재료, 가로·세로(cm), 태그(최대 10개)
- **제목은 비워 둘 수 있음 (팀 결정, D1 변경).** 제목이 없으면 `title: null`이고, 관람 화면에서는 프론트가 "무제"로 표시합니다. 수정할 때 `null`이나 빈 글자를 보내면 제목이 지워집니다.
- 여러 장 추가: 사진을 `POST /uploads/images`로 한 장씩 올린 뒤 id들을 보냅니다. 보낸 순서대로 맨 뒤에 붙고, 같은 사진은 한 번만 들어갑니다. 하나라도 잘못된 사진이 있으면 아무것도 만들지 않습니다 (422 `IMAGE_NOT_FOUND`).
- 태그: `#`과 앞뒤 공백은 빼고 저장, 영문은 소문자, 중복 제거, 입력 순서 유지. 띄어쓰기 불가
- 꾸미기 코드 값: 액자 `none` · `black` · `wood` · `gold` / 매트 `none` · `narrow` · `normal` · `wide` / 캡션 `bottom` · `right` · `hidden` / 크기 `small` · `medium` · `large` / 스포트라이트 true·false
- "초기화" 기본값: 액자 none, 매트 none, 캡션 bottom, 크기 medium, 스포트라이트 false
- `position`: 전시 안 순서(1부터). 새 작품은 맨 뒤, 삭제하면 뒤 번호가 당겨짐. 순서 바꾸기는 `blocks`에서
- 작품은 속한 전시회를 볼 수 있는 사람만 볼 수 있음 (공개 범위 그대로 따름)
- 발행한 전시회의 마지막 작품은 지울 수 없음 (422 `LAST_ARTWORK`)
- 전시회를 지우면 작품도 함께 지워짐. 다른 전시로 복사한 작품은 남음
- 전시회당 작품 최대 100점

## blocks ✅ (화면 D4, D4-2, D4-3, D1 순서 관리, 10-1~3)

| 메서드 | 경로 | 인증 | 설명 |
|---|---|---|---|
| GET | `/exhibitions/{id}/blocks` | 🌐 | 관람 순서대로 작품·글·구분선 블록. 편집(D4)과 관람(10-1~3)에서 같이 씀 |
| PUT | `/exhibitions/{id}/blocks` | 👤 | 전시 구성 전체 저장 (D4 "저장", D1 "순서 관리") |

- 응답: `{intro, items}`. `intro`는 맨 위 고정 소개글(전시회 `description`)입니다.
- 블록: `{id, type, artwork, text, divider}` 중 type에 맞는 하나만 채워집니다.
  - `artwork`: `{id, number, title, image_url, year, medium}`. 자세한 정보는 `GET /exhibitions/{id}/artworks`와 id로 맞춰 씁니다.
  - `text`: `{style: quote|body|heading, content, align: left|center}`. 인용형·본문형·제목형
  - `divider`: `{style: line|space}`. 구분선·여백
- 글 내용은 **마크다운**(프론트와 결정): `**굵게**`, `*기울임*`, `[링크](https://...)`, 줄바꿈. 1~500자. 링크는 http/https만 허용합니다. ⚠️ 프론트는 마크다운 안의 HTML 태그를 그대로 그리지 않게 표시해야 합니다.
- 저장할 때는 전체 블록을 순서대로 보냅니다. 전시의 작품은 모두 한 번씩 들어 있어야 합니다 (아니면 422 `BLOCKS_ARTWORKS_MISMATCH`).
- 블록 순서대로 작품 번호(`position`, "01")가 다시 매겨집니다.
- 작품을 추가·불러오기하면 맨 뒤에 작품 블록이 자동으로 붙고, 작품을 지우면 블록도 사라집니다.
- 링크 공개 전시는 `?share_slug=`를 함께 보냅니다.

## follows ✅ (화면 9, 10-1, 13, C1, C8)

이웃은 한쪽이 추가하는 방식입니다 (팔로우와 같음).

| 메서드 | 경로 | 인증 | 설명 |
|---|---|---|---|
| PUT | `/users/{id}/follow` | 🔑 | 이웃 추가. 이미 이웃이어도 200. 나 자신은 422 `CANNOT_FOLLOW_SELF` |
| DELETE | `/users/{id}/follow` | 🔑 | 이웃 취소. 이웃이 아니어도 200 |
| GET | `/users/{id}/following?limit=&offset=` | 🔑 | 이 사람이 추가한 이웃 목록 (C8, C1 미리보기). 최근 추가한 순서 |
| GET | `/users/{id}/followers?limit=&offset=` | 🔑 | 이 사람을 추가한 사람 목록 (C8-2) |

- 추가·취소 응답: `{user_id, is_following, follower_count}`. 버튼 상태와 숫자를 바로 바꿀 수 있습니다.
- 목록 응답: `{total, items}`. 각 항목에 `is_following`(내가 이 사람을 추가했는지, 맞이웃 표시용)과 `is_me`(버튼 숨김용)가 있습니다. `limit`은 1~100, 기본 20입니다.
- 프로필에 이웃 수가 추가됐습니다.
  - `GET /users/me`, `PATCH /users/me`: `follower_count`, `following_count`
  - `GET /users/{id}`: 위 두 값 + `is_following`, `is_me`. 로그인하지 않아도 볼 수 있고, 그때 `is_following`은 false입니다.
- 이웃으로 추가하면 그 작가의 "이웃 공개" 전시를 볼 수 있습니다.

## home ✅ (화면 4, 5)

| 메서드 | 경로 | 인증 | 설명 |
|---|---|---|---|
| GET | `/home` | 🌐 | 이번 주의 추천 전시 1개(`featured`) + 지금 인기 있는 전시회 10개(`popular`) |
| GET | `/exhibitions?category=&sort=popular\|latest&limit=&offset=` | 🌐 | 공개 전시 목록 (04 인기·최신 탭, 05 카테고리 선택 후) |
| GET | `/categories` | 🌐 | 카테고리 8개(화면 순서), 대표 이미지, 전시 수 |

- 전체 공개 + 발행 + 기간이 끝나지 않은 전시만 나옵니다.
- **인기**(팀 결정): 최근 7일 동안 받은 좋아요 수 → 같으면 전체 좋아요 수 → 최근 발행 순. 추천 전시는 인기 1위이고, `popular`에서는 빠집니다.
- **최신**: 최근 발행 순
- 카드: `id, title, subtitle, category, cover_image_url, start_date, end_date, owner, like_count, published_at`. `like_count`는 전체 좋아요 수이고, "좋아요 수 표시"가 꺼져 있으면 작가 본인이 아니면 null입니다.
- 카테고리 대표 이미지는 그 카테고리 인기 1위 전시의 표지이고, 전시가 없으면 null입니다 (프론트 기본 그라데이션).

## likes ✅ (화면 9, 10-3, 10-4, 12, C1)

| 메서드 | 경로 | 인증 | 설명 |
|---|---|---|---|
| PUT / DELETE | `/exhibitions/{id}/like` | 🔑 | 전시회 좋아요 / 취소 |
| PUT / DELETE | `/artworks/{id}/like` | 🔑 | 작품 좋아요 / 취소 |
| PUT / DELETE | `/guestbook/{id}/like` | 🔑 | 방명록 좋아요 / 취소 (`guestbook` 참고) |

- 응답: `{is_liked, like_count}`. 이미 눌렀거나 누르지 않았어도 200입니다.
- 볼 수 있는 전시회에만 누를 수 있고(아니면 404), 발행 전 전시회는 422 `NOT_PUBLISHED`입니다.
- "좋아요 수 표시"가 꺼진 전시회는 작가 본인이 아니면 `like_count`가 `null`입니다 (전시회·작품 모두).
- 전시회 상세의 `stats`: `{view_count, like_count, is_liked}`. 작품 응답에도 `like_count`, `is_liked`가 있습니다.
- 내 전시회 목록(C1) 항목에 `view_count`, `like_count`가 있습니다.
- 작품을 불러오기(복사)하면 좋아요는 0부터 시작합니다.

**조회수**
- `GET /exhibitions/{id}`, `GET /e/{slug}`를 부르면 1 오릅니다. 따로 호출할 API는 없습니다.
- 작가 본인, 임시저장 전시, 같은 사람이 30분 안에 다시 본 경우는 세지 않습니다.
- 로그인하지 않은 사람은 IP와 브라우저 정보로 구분합니다 (해시만 저장). ⚠️ 배포할 때 프록시(nginx 등) 뒤에 두면 uvicorn에 `--proxy-headers --forwarded-allow-ips=<프록시 IP>`를 줘야 실제 IP로 구분됩니다.

**링크 공개 전시** (`visibility: link`)
- `/e/{slug}`로 들어온 사람이 작품 목록·작품 상세·좋아요 API를 부를 때는 `?share_slug={slug}`를 함께 보내야 합니다. 없으면 404입니다.

## guestbook ✅ (화면 10-3, 12)

| 메서드 | 경로 | 인증 | 설명 |
|---|---|---|---|
| GET | `/exhibitions/{id}/guestbook?sort=latest\|likes&limit=&offset=` | 🌐 | 방명록 목록. 10-3 미리보기는 `limit=1` |
| POST | `/exhibitions/{id}/guestbook` | 🔑 | 방명록 남기기 (1~300자, 줄바꿈 가능) |
| DELETE | `/guestbook/{id}` | 🔑 | 글쓴이 또는 전시 작가가 삭제 |
| PUT / DELETE | `/guestbook/{id}/like` | 🔑 | 방명록 좋아요 / 취소 |

- 목록 응답: `{total, items}`. 각 글에 `author{id, username, nickname, profile_image_url}`, `content`, `like_count`, `is_liked`, `can_delete`, `created_at`. "2시간 전" 표시는 프론트에서 `created_at`으로 계산합니다.
- 전시회 상세 `stats.guestbook_count`가 "방명록 327"의 숫자입니다.
- 발행한 전시회에만 남길 수 있습니다 (422 `NOT_PUBLISHED`).
- "방명록 허용"을 끄면 새 글은 422 `GUESTBOOK_DISABLED`이고, 기존 글은 작가 본인만 봅니다 (다른 사람에게는 빈 목록, 개수 0). 내가 쓴 글은 언제든 지울 수 있습니다.
- "좋아요 수 표시"가 꺼진 전시회는 방명록 좋아요 수도 작가 본인이 아니면 `null`입니다.
- 링크 공개 전시는 `?share_slug=`를 함께 보냅니다 (목록, 작성, 좋아요).
- 수정 기능은 디자인에 없어서 만들지 않았습니다.

## comments ✅ (화면 10-4 ~ 10-7, D6)

| 메서드 | 경로 | 인증 | 설명 |
|---|---|---|---|
| GET | `/artworks/{id}/comments?sort=latest\|likes&limit=&offset=` | 🌐 | 최상위 댓글 목록 + 각 댓글의 답글 수 (10-5) |
| GET | `/comments/{id}/replies?limit=&offset=` | 🌐 | 답글 목록, 오래된 순 (10-7 "답글 2개 보기") |
| POST | `/artworks/{id}/comments` | 🔑 | 댓글 남기기. 답글이면 `parent_id` (10-6) |
| PATCH | `/comments/{id}` | 🔑 | 내 댓글 수정 (10-7) |
| DELETE | `/comments/{id}` | 🔑 | 글쓴이 또는 전시 작가가 삭제 (10-7) |
| PUT / DELETE | `/comments/{id}/like` | 🔑 | 댓글 좋아요 / 취소 |

- 목록 응답: `{comment_count, total, items}`. `comment_count`는 답글 포함 전체 수("댓글 28"), `total`은 최상위 댓글 수(페이지 넘김용)입니다.
- 각 댓글: `author`, `is_artist`("작가" 배지), `content`, `like_count`, `is_liked`, `reply_count`, `can_edit`, `can_delete`, `is_deleted`, `created_at`, `edited_at`
- 답글은 한 단계만: 답글에 답글을 달면 같은 댓글 아래로 붙습니다.
- 답글이 달린 댓글을 지우면 "삭제된 댓글입니다"로 남고(`is_deleted: true`, 내용·작성자 null), 마지막 답글까지 지워지면 사라집니다.
- 작품 응답에 `comment_count`가 있습니다 (10-4).
- 공개 설정에 `allow_artwork_comments`(기본 true)가 추가됐습니다 (D6). 끄면 새 댓글은 422 `COMMENTS_DISABLED`, 기존 댓글은 작가 본인만 봅니다.
- 발행한 전시회의 작품에만 남길 수 있고, "좋아요 수 표시" 설정과 링크 공개의 `?share_slug=`는 방명록과 같습니다.

## notifications ✅ (화면 15)

| 메서드 | 경로 | 인증 | 설명 |
|---|---|---|---|
| GET | `/notifications?category=&limit=&offset=` | 🔑 | 알림 목록, 최근 순. `unread_count` 포함 |
| GET | `/notifications/unread-count` | 🔑 | 안 읽은 알림 수 (종 아이콘 빨간 점). 30초쯤마다 호출 |
| POST | `/notifications/read-all?category=` | 🔑 | 모두 읽음 (종류 지정 가능) |
| POST | `/notifications/{id}/read` | 🔑 | 하나 읽음 (눌렀을 때) |

**앱 안 알림만 (팀 결정: 웹으로 시연).** 웹 푸시는 없습니다.

| type | category (필터 칩) | 문구 예 | 받는 사람 |
|---|---|---|---|
| `exhibition_opened` | exhibition 전시 | mina님의 전시 도시의 빛이 오픈했어요 | 오픈 알림 신청자 + 이웃 |
| `exhibition_opening_soon` | exhibition 전시 | jun님의 전시 오픈이 D-1 남았어요 | 오픈 알림 신청자 |
| `exhibition_like` | like 좋아요 | sumin님이 내 전시를 좋아해요 | 작가 |
| `artwork_like` | like 좋아요 | soo님 외 3명이 작품을 좋아해요 | 작가 |
| `guestbook` | guestbook 방명록 | hyeon님이 방명록을 남겼어요 "사진 너무 좋아요!" | 작가 |
| `artwork_comment` | comment 댓글 | ○○님이 작품에 댓글을 남겼어요 "…" | 작가 |
| `comment_reply` | comment 댓글 | ○○님이 내 댓글에 답글을 남겼어요 "…" | 원래 댓글 쓴 사람 |
| `follow` | follow 이웃 | jiwoo님이 나를 이웃으로 추가했어요 | 추가된 사람 |

- 각 알림: `message`(그대로 보여주면 됨), `actor`(프로필 사진, 굵게 표시할 이름), `others_count`, `exhibition`/`artwork`(눌렀을 때 이동), `preview`, `is_read`, `created_at`
- 좋아요는 읽기 전까지 같은 대상끼리 묶입니다 ("외 N명"). 이웃 추가·취소를 반복해도 알림은 하나만 남습니다.
- 내가 한 일은 나에게 알리지 않습니다. 전시·작품이 지워지면 관련 알림도 지워집니다.
- 필터 칩 순서 (디자인): 전체 · 전시(`exhibition`) · 댓글(`comment`) · 좋아요(`like`) · 방명록(`guestbook`) · 이웃(`follow`)

## search ✅ (화면 6)

| 메서드 | 경로 | 인증 | 설명 |
|---|---|---|---|
| GET | `/search?q=&limit=` | 🌐 | 통합 검색: 전시·작가·태그 섹션별로 `limit`개씩 (기본 10) |
| GET | `/search/exhibitions?q=&limit=&offset=` | 🌐 | 전시 더보기 |
| GET | `/search/artists?q=&limit=&offset=` | 🌐 | 작가 더보기 |
| GET | `/search/recent` | 🔑 | 최근 검색어 (최근 순 10개) |
| DELETE | `/search/recent?q=` | 🔑 | `q`가 있으면 그 검색어만(×), 없으면 전부 지우기 |
| GET | `/search/suggestions` | 🌐 | 추천 검색어 5개 |

- **전시**: 제목·부제·소개·작가 이름(닉네임·아이디)·작품 제목에 검색어가 들어 있거나, 한 단어면 그 이름의 태그가 붙은 작품이 있는 전시. 전체 공개·발행·기간 안 끝난 전시만, 인기순. 카드는 홈과 같습니다.
- **`#바다`처럼 #로 시작하면 태그로만** 찾습니다 (작가 섹션은 비어 있음).
- **작가**: 아이디·닉네임에 검색어가 들어간 사람. 아이디가 똑같은 사람 → 이웃이 많은 순. `follower_count` 포함
- **태그**: 이름에 검색어가 들어간 태그 중 공개 전시에 쓰인 것, 쓰인 전시 수(`exhibition_count`) 순
- 대소문자 구분 없음, `%`·`_`도 글자 그대로 찾습니다. 검색어는 1~50자 (비면 422).
- **최근 검색어**: 로그인한 상태로 `/search`를 부르면 저장됩니다. 같은 검색어는 한 번만, 10개까지.
- **추천 검색어 (팀 결정: 자동)**: 최근 7일 동안 **2명 이상**이 검색한 말을 많이 찾은 순으로 → 모자라면 인기 태그로 채웁니다. 한 사람만 검색한 말은 다른 사람에게 보이지 않습니다.

## 실시간 관람자 수 ✅ (화면 10-1 "지금 12명 관람 중", E4) — `likes` 안에 있음

| 메서드 | 경로 | 인증 | 설명 |
|---|---|---|---|
| POST | `/exhibitions/{id}/presence` | 🌐 | 관람 중 신호. 관람 화면이 열려 있는 동안 **30초마다** 호출 |

- 응답 `{live_viewer_count}`: 최근 1분 안에 신호를 보낸 사람 수 (작가 본인 제외, 같은 사람은 한 번). 전시회 상세 `stats.live_viewer_count`에도 있습니다.
- "실시간 관람자 수 표시"(`settings.show_live_viewers`)를 끄면 작가 본인이 아니면 `null`입니다.
- 사람 구분은 조회수와 같습니다 (로그인: 계정, 아니면 IP·브라우저 해시). 10분 넘은 신호는 서버가 지웁니다.
- 링크 공개 전시는 `?share_slug=`를 함께 보냅니다.

## recommendations ✅ (화면 7, 8)

| 메서드 | 경로 | 인증 | 설명 |
|---|---|---|---|
| POST | `/recommendations` | 🔑 | 원하는 전시 문장(`query`) + 분위기(`moods`)로 공개 전시 3개 추천. "다시 추천받기"는 `exclude_ids` |

**AI 서비스: Google Gemini (팀 결정, 요금 때문에 GPT에서 변경).** [Google AI Studio](https://aistudio.google.com)에서 받은 키를 `.env`에 `GEMINI_API_KEY`, 쓸 모델 이름을 `GEMINI_MODEL`로 넣으면 동작합니다.

- 요청: `{query, moods, exclude_ids}`. `query`(100자)와 `moods` 중 하나는 있어야 합니다.
  - 분위기 코드: `calm` 차분한 · `warm` 따뜻한 · `emotional` 감성적인 · `lively` 활기찬 · `vintage` 빈티지한 · `modern` 모던한
- 응답: `{source, items: [{exhibition, reason}]}`. `exhibition`은 홈 카드와 같고, `reason`이 08의 한 줄 설명입니다.
- 동작: 공개 전시 중 단어가 맞는 전시 + 인기 전시로 후보를 최대 50개 만들고, 후보의 제목·부제·소개·카테고리·태그를 Gemini에 보내 3개와 추천 이유를 받습니다. 후보에 없는 전시를 고르면 버립니다.
- **Gemini를 쓸 수 없으면** (키 없음, 오류, 이상한 응답) 단어 매칭으로 대신 추천하고 `source: "keyword"`가 됩니다. 이유는 전시 부제나 소개 첫 문장입니다.
- 한 사람당 1분에 5번 (넘으면 429 `TOO_MANY_REQUESTS`). 서버 프로세스마다 따로 셉니다.
- ⚠️ 사용자가 입력한 문장과 공개 전시 정보가 Google로 전송됩니다. 무료 사용량으로 쓰면 Google이 입력 내용을 서비스 개선에 쓸 수 있습니다.

---|---|---|---|
| POST | `/recommendations` | 🔑 | 원하는 전시 문장 + 분위기(차분한, 따뜻한 등)를 받아 전시 3개 추천 |

❓ 사용할 AI 서비스와 추천 방식을 정해야 합니다.

---

## 결정이 필요한 것

| 항목 | 영향 받는 앱 |
|---|---|
| 이메일 입력란 (로그인만 지원, 가입에는 없음) | `signup`, `users` |
| 화면 없는 기능: 비밀번호 변경·탈퇴·신고 → **디자인에 없어서 만들지 않음 (팀 결정)**. 화면이 생기면 추가 | `users`, `reports` |
