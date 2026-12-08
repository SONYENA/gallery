// 백엔드 연결 모음. 아직 화면에서는 쓰지 않아도 돼요 (화면은 mock 데이터로 계속 동작).
// 주소는 프로젝트 맨 바깥 .env.local 에  VITE_API_URL=서버주소  라고 적어요. (/api/v1 은 붙이지 않아요)
// 배포 빌드에서 비워 두면 화면과 같은 주소의 /api 를 써요 (deploy/Caddyfile이 백엔드로 연결)
const BASE_URL = import.meta.env.VITE_API_URL || (import.meta.env.PROD ? '' : 'http://localhost:8000')
const API = `${BASE_URL}/api/v1`

// ───────── 서버가 쓰는 값 ↔ 화면에 보이는 글자 ─────────
export const CATEGORY = {
  travel: '여행', daily: '일상', landscape: '풍경', portrait: '인물',
  film: '필름사진', music: '음악', art: '전시·예술', etc: '기타',
}
export const THEME = { modern_white: '모던 화이트', warm_beige: '웜 베이지', dark_gallery: '다크 갤러리', classic_wood: '클래식 우드' }
export const LAYOUT = { wall: '벽면 갤러리', grid: '그리드', slide: '슬라이드' }
export const FONT = { serif: '명조체', sans: '고딕체' }
export const COVER_STYLE = { image_full: '이미지 전체', image_title: '이미지 + 제목', title_only: '제목만' }
export const VISIBILITY = { public: '전체 공개', followers: '이웃 공개', link: '링크 공개', private: '나만 보기' }
// 화면 글자 → 서버 값 (예: '여행' → 'travel')
export const toCode = (table, label) => Object.keys(table).find((k) => table[k] === label)

// ───────── 로그인 토큰 보관 ─────────
export const tokens = {
  get access() { return localStorage.getItem('accessToken') },
  get refresh() { return localStorage.getItem('refreshToken') },
  save(t) {
    localStorage.setItem('accessToken', t.access_token)
    localStorage.setItem('refreshToken', t.refresh_token)
  },
  clear() {
    localStorage.removeItem('accessToken')
    localStorage.removeItem('refreshToken')
  },
}

// 토큰 재발급은 한 번에 하나만 보내요 (여러 요청이 동시에 만료돼도 같은 토큰으로 중복 요청하면 안 돼요)
let refreshing = null
function refreshTokens() {
  if (!refreshing) {
    refreshing = (async () => {
      let res
      try {
        res = await fetch(`${API}/login/refresh`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ refresh_token: tokens.refresh }),
        })
      } catch {
        throw new Error('서버에 연결할 수 없어요. 주소와 서버 실행 여부를 확인해 주세요.')
      }
      if (!res.ok) throw new Error('REFRESH_FAILED')
      tokens.save(await res.json())
    })().finally(() => { refreshing = null })
  }
  return refreshing
}

async function send(path, options) {
  const headers = { ...(options.headers || {}) }
  // 파일 업로드(FormData)는 Content-Type을 브라우저가 알아서 붙여요
  if (!(options.body instanceof FormData)) headers['Content-Type'] = 'application/json'
  if (tokens.access) headers.Authorization = `Bearer ${tokens.access}`
  try {
    return await fetch(`${API}${path}`, { ...options, headers })
  } catch {
    throw new Error('서버에 연결할 수 없어요. 주소와 서버 실행 여부를 확인해 주세요.')
  }
}

async function request(path, options = {}) {
  let res = await send(path, options)

  // 토큰이 만료됐으면(401) 새 토큰을 받아서 한 번만 다시 보내요
  if (res.status === 401 && tokens.refresh && !path.startsWith('/login')) {
    try {
      await refreshTokens()
    } catch (e) {
      if (e.message === 'REFRESH_FAILED') {
        tokens.clear()
        window.location.assign('/login')
        throw new Error('로그인이 만료됐어요. 다시 로그인해 주세요.')
      }
      throw e
    }
    res = await send(path, options)
  }

  if (!res.ok) {
    let msg = `요청 실패: ${res.status}`
    try {
      const body = await res.json()
      msg = (body.errors && body.errors[0] && body.errors[0].message) || body.message || msg
    } catch { /* 본문이 없으면 기본 메시지 */ }
    throw new Error(msg)
  }
  return res.status === 204 ? null : res.json()
}

const json = (method, data) => ({ method, body: JSON.stringify(data) })

// ───────── 회원가입 / 로그인 ─────────
export const signup = (username, password, passwordConfirm) =>
  request('/signup', json('POST', { username, password, password_confirm: passwordConfirm }))

export const login = async (identifier, password) => {
  const t = await request('/login', json('POST', { identifier, password }))
  tokens.save(t)
  return t
}

export const logout = async () => {
  try {
    if (tokens.refresh) await request('/logout', json('POST', { refresh_token: tokens.refresh }))
  } finally {
    tokens.clear()
  }
}

// ───────── 사용자 ─────────
export const getMe = () => request('/users/me')
export const updateMe = (data) => request('/users/me', json('PATCH', data)) // { nickname, bio, profile_image_id }
export const getProfile = (userId) => request(`/users/${userId}`)

// ───────── 이미지 / 장소 / 음악 ─────────
export const uploadImage = (file) => {
  const form = new FormData()
  form.append('file', file) // 서버가 기다리는 필드 이름이 file 이에요
  return request('/uploads/images', { method: 'POST', body: form }) // → { id, url, width, height }
}
export const searchPlaces = (q) => request(`/places/search?q=${encodeURIComponent(q)}`) // → { items: [...] }
export const getMusic = () => request('/music/tracks') // → { provider, genres: [{ code, label, tracks }] }

// ───────── 전시회 ─────────
export const createExhibition = () => request('/exhibitions', json('POST', {})) // 임시저장으로 생성
export const getExhibition = (id) => request(`/exhibitions/${id}`)
export const getExhibitionBySlug = (slug) => request(`/e/${slug}`)
export const getMyExhibitions = (status) =>
  request(`/users/me/exhibitions${status ? `?status=${status}` : ''}`) // status: 'published' | 'draft'
export const saveBasicInfo = (id, data) => request(`/exhibitions/${id}`, json('PATCH', data)) // C2
export const saveDesign = (id, data) => request(`/exhibitions/${id}/design`, json('PATCH', data)) // C3, C4
export const saveSettings = (id, data) => request(`/exhibitions/${id}/settings`, json('PATCH', data)) // D6
export const getPublishCheck = (id) => request(`/exhibitions/${id}/publish-check`)
export const publishExhibition = (id) => request(`/exhibitions/${id}/publish`, json('POST', {}))
export const deleteExhibition = (id) => request(`/exhibitions/${id}`, { method: 'DELETE' })

// ───────── 아직 서버에 없는 것 (작품 · 방명록 · 좋아요 · 이웃 · 알림) ─────────
// 서버에 API가 생기면 여기에 추가해요. 그 전까지는 mocks/data.js 를 써요.
export const mediaUrl = (u) => (!u ? '' : /^https?:/.test(u) ? u : BASE_URL + u)
export const listArtworks = (exId) => request(`/exhibitions/${exId}/artworks`)
export const getArtwork = (id) => request(`/artworks/${id}`)
export const likeArtwork = (id) => request(`/artworks/${id}/like`, { method: 'PUT' })
export const unlikeArtwork = (id) => request(`/artworks/${id}/like`, { method: 'DELETE' })
export const likeExhibition = (exId) => request(`/exhibitions/${exId}/like`, { method: 'PUT' })
export const unlikeExhibition = (exId) => request(`/exhibitions/${exId}/like`, { method: 'DELETE' })
export const listGuestbook = (exId, limit = 20) => request(`/exhibitions/${exId}/guestbook?limit=${limit}`)
export const createArtwork = (exId, data) => request(`/exhibitions/${exId}/artworks`, json('POST', data))
export const updateArtwork = (id, data) => request(`/artworks/${id}`, json('PATCH', data))
export const deleteArtwork = (id) => request(`/artworks/${id}`, { method: 'DELETE' })
export const saveArtworkStyle = (id, data) => request(`/artworks/${id}/style`, json('PATCH', data))
export const follow = (userId) => request(`/users/${userId}/follow`, { method: 'PUT' })
export const unfollow = (userId) => request(`/users/${userId}/follow`, { method: 'DELETE' })
export const addGuestbook = (exId, content) => request(`/exhibitions/${exId}/guestbook`, json('POST', { content }))
export const getGuestbook = (exId, sort) => request(`/exhibitions/${exId}/guestbook?sort=${sort}&limit=100`)
export const updateGuestbook = (entryId, content) => request(`/guestbook/${entryId}`, json('PATCH', { content }))
export const deleteGuestbook = (entryId) => request(`/guestbook/${entryId}`, { method: 'DELETE' })
export const likeGuestbook = (entryId) => request(`/guestbook/${entryId}/like`, { method: 'PUT' })
export const unlikeGuestbook = (entryId) => request(`/guestbook/${entryId}/like`, { method: 'DELETE' })
export const getFollowers = (userId) => request(`/users/${userId}/followers?limit=100`)

// ───── 작품 댓글 (10-5 ~ 10-7) ─────
export const listComments = (artId, sort = 'latest') => request(`/artworks/${artId}/comments?sort=${sort}&limit=100`) // { comment_count, total, items }
export const listReplies = (commentId) => request(`/comments/${commentId}/replies?limit=100`) // { total, items }
export const addComment = (artId, content, parentId) =>
  request(`/artworks/${artId}/comments`, json('POST', parentId ? { content, parent_id: parentId } : { content }))
export const updateComment = (id, content) => request(`/comments/${id}`, json('PATCH', { content }))
export const deleteComment = (id) => request(`/comments/${id}`, { method: 'DELETE' })
export const likeComment = (id) => request(`/comments/${id}/like`, { method: 'PUT' })
export const unlikeComment = (id) => request(`/comments/${id}/like`, { method: 'DELETE' })
// 작가의 전시회 (13, 10-3 '다른 전시회')
export const getAuthorExhibitions = (userId, excludeId, limit = 20) =>
  request(`/users/${userId}/exhibitions?limit=${limit}${excludeId ? `&exclude_exhibition_id=${excludeId}` : ''}`) // { total, items }
export const getFollowing = (userId, limit = 20) => request(`/users/${userId}/following?limit=${limit}`)
// 전시 구성 (D4, 10-1 ~ 10-3)
export const getBlocks = (exId) => request(`/exhibitions/${exId}/blocks`) // { intro, items }
export const saveBlocks = (exId, blocks) => request(`/exhibitions/${exId}/blocks`, json('PUT', { blocks }))
// 홈 · 카테고리 (04, 05)
export const getHome = () => request('/home') // { featured, popular }
export const listExhibitions = ({ category, sort = 'popular', limit = 30, offset = 0 } = {}) =>
  request(`/exhibitions?sort=${sort}&limit=${limit}&offset=${offset}${category ? `&category=${category}` : ''}`) // { total, items }
export const getCategories = () => request('/categories') // { items: [{ code, label, cover_image_url, exhibition_count }] }
export const toTrack = (m) => (m ? { id: m.id, title: m.title, artist: m.artist, audio: mediaUrl(m.audio_url), license: m.license_name, licenseUrl: m.license_url, duration: m.duration_seconds } : null)// 알림 (15) — category: exhibition | like | guestbook | follow | comment
export const listNotifications = ({ category = '', limit = 50, offset = 0 } = {}) =>
  request(`/notifications?limit=${limit}&offset=${offset}${category ? `&category=${category}` : ''}`) // { unread_count, total, items }
export const getUnreadCount = () => request('/notifications/unread-count') // { unread_count }
export const readNotification = (id) => request(`/notifications/${id}/read`, { method: 'POST' })
export const readAllNotifications = (category = '') => request(`/notifications/read-all${category ? `?category=${category}` : ''}`, { method: 'POST' })
// 오픈 예약 (E3, E4)
export const scheduleExhibition = (id, data) => request(`/exhibitions/${id}/schedule`, json('POST', data)) // { opens_at, notify_followers, show_poster_before_open, show_live_viewers }
export const cancelSchedule = (id) => request(`/exhibitions/${id}/schedule`, { method: 'DELETE' })
export const setOpenAlert = (id) => request(`/exhibitions/${id}/open-alert`, { method: 'PUT' }) // { is_waiting, waiting_count }
export const cancelOpenAlert = (id) => request(`/exhibitions/${id}/open-alert`, { method: 'DELETE' })
// 내 작품 불러오기 (D4-2) — 복사로 가져와요
export const listMyArtworks = (excludeExhibitionId) =>
  request(`/users/me/artworks${excludeExhibitionId ? `?exclude_exhibition_id=${excludeExhibitionId}` : ''}`) // { items: [{ id, title, image_url, year, medium, exhibition_id, exhibition_title }] }
export const importArtworks = (exId, artworkIds) => request(`/exhibitions/${exId}/artworks/import`, json('POST', { artwork_ids: artworkIds }))
// ───────── 검색 (06) / AI 추천 (07·08) / 지금 관람 중 (10-1) ─────────
const qs = (q) => encodeURIComponent(q)
export const searchAll = (q, limit = 10) => request(`/search?q=${qs(q)}&limit=${limit}`) // { query, exhibitions, artists, tags }
export const searchExhibitions = (q, { limit = 20, offset = 0 } = {}) => request(`/search/exhibitions?q=${qs(q)}&limit=${limit}&offset=${offset}`)
export const searchArtists = (q, { limit = 20, offset = 0 } = {}) => request(`/search/artists?q=${qs(q)}&limit=${limit}&offset=${offset}`)
export const getRecentSearches = () => request('/search/recent') // { items: [말] } (로그인 필요)
export const deleteRecentSearch = (q) => request(`/search/recent${q ? `?q=${qs(q)}` : ''}`, { method: 'DELETE' })
export const getSearchSuggestions = () => request('/search/suggestions') // { items: [말] }
export const recommendExhibitions = ({ query = '', moods = [], excludeIds = [] }) =>
  request('/recommendations', json('POST', { query, moods, exclude_ids: excludeIds })) // { source, items: [{ exhibition, reason }] }
export const sendPresence = (exId) => request(`/exhibitions/${exId}/presence`, { method: 'POST' }) // { live_viewer_count }
 