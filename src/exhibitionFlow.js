import {
  createExhibition, saveBasicInfo, saveDesign, saveSettings, publishExhibition,
  CATEGORY, toCode,
} from './api'

const KEY = 'exId'
export const getExId = () => sessionStorage.getItem(KEY)
export const clearFlow = () => {
  sessionStorage.removeItem(KEY)
  sessionStorage.removeItem('exDraft')
  sessionStorage.removeItem('cpLocal')
  sessionStorage.removeItem('addQueue')
}

// 전시가 아직 서버에 없으면 먼저 만들어요 (임시저장 상태로 생성)
async function ensureId() {
  let id = getExId()
  if (!id) {
    const ex = await createExhibition()
    id = String(ex.id)
    sessionStorage.setItem(KEY, id)
  }
  return id
}

// C2 기본 정보
export async function saveBasic(form) {
  const id = await ensureId()
  const category = toCode(CATEGORY, form.category) || (form.category === '스트릿' ? 'film' : undefined)
  const data = {
    title: (form.title || '').trim() || undefined,
    subtitle: (form.subtitle || '').trim() || null,
    category,
    start_date: form.startDate || null,
    end_date: form.endDate || null,
    description: (form.intro || '').trim() || null,
    place: form.place
      ? {
          id: form.placeId ? String(form.placeId) : null,
          name: form.place,
          road_address: form.placeRoad || form.placeAddress || '',
          address: form.placeJibun || form.placeAddress || '',
          lat: form.placeLat ?? null,
          lng: form.placeLng ?? null,
          map_url: form.placeMapUrl || null,
        }
      : null,
  }
  if (form.coverId) data.cover_image_id = form.coverId
  return saveBasicInfo(id, data)
}

const THEME_CODE = { white: 'modern_white', pop: 'warm_beige', dark: 'dark_gallery', wood: 'classic_wood' }

// C3, C4 전시관 꾸미기
export async function saveDesignStep({ theme, bg, font, layout, accent, coverStyle, musicId, musicAutoplay }) {
  const id = await ensureId()
  return saveDesign(id, {
    theme: THEME_CODE[theme] || theme,
    layout: layout || 'wall',
    background_color: bg,
    accent_color: accent || undefined,
    font,
    cover_style: coverStyle || 'image_title',
    ...(musicId !== undefined ? { music_track_id: musicId } : {}), // null이면 음악 없음
    ...(musicAutoplay !== undefined ? { music_autoplay: musicAutoplay } : {}),
  })
}

// D6 공개 설정 저장 + 발행
export async function publishFlow(visibility, o) {
  const id = await ensureId()
  await saveSettings(id, {
    visibility: visibility === 'neighbor' ? 'followers' : visibility,
    allow_guestbook: o.allowGuestbook,
    allow_artwork_comments: o.allowComments,
    show_like_count: o.showLikes,
    allow_save_share: o.allowSave,
    auto_close_after_end: o.autoPrivate,
  })
  return publishExhibition(id)
}
