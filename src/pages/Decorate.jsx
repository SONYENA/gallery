import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import Header from '../components/Header'
import Button from '../components/Button'
import { getExhibition, getMusic, toTrack, mediaUrl } from '../api'
import { player, usePlayer } from '../lib/player'
import { getExId, saveDesignStep } from '../exhibitionFlow'

const THEMES = [
  { id: 'modern_white', name: '모던 화이트', bg: '#ffffff' },
  { id: 'warm_beige', name: '웜 베이지', bg: '#f5f0e8' },
  { id: 'dark_gallery', name: '다크 갤러리', bg: '#2b2a28' },
  { id: 'classic_wood', name: '클래식 우드', bg: '#b88b5e' },
]
const COLORS = ['#ffffff', '#f5f0e8', '#d9cfc0', '#8fa3c4', '#2b2a28']
const ACCENTS = ['#8b6f55', '#c9a96a', '#6f8f7a', '#7a8fb0', '#b5654a']
const LAYOUTS = [
  { id: 'wall', name: '벽면 갤러리' },
  { id: 'grid', name: '그리드' },
  { id: 'slide', name: '슬라이드' },
]
const COVERS = [
  { id: 'image_full', name: '이미지 전체' },
  { id: 'image_title', name: '이미지 + 제목' },
  { id: 'title_only', name: '제목만' },
]
const FONTS = [
  { id: 'serif', name: '가나다 Aa', sub: '명조체', family: "'Noto Serif KR', serif" },
  { id: 'sans', name: '가나다 Aa', sub: '고딕체', family: "'Noto Sans KR', sans-serif" },
]

const isDark = (hex) => {
  const n = parseInt(hex.slice(1), 16)
  const r = n >> 16, g = (n >> 8) & 255, b = n & 255
  return (r * 299 + g * 587 + b * 114) / 1000 < 140
}

function Chips({ items, value, onChange }) {
  return (
    <div className="chip-row">
      {items.map((i) => (
        <button key={i.id} className={value === i.id ? 'chip active' : 'chip'} onClick={() => onChange(i.id)}>
          {i.name}
        </button>
      ))}
    </div>
  )
}

// C3, C4 전시관 꾸미기 (위 미리보기가 바로바로 바뀌어요)
// 배경 음악 고르기 (서버 곡 목록, 눌러서 미리듣기)
function MusicPicker({ value, onChange, autoplay, onAutoplay }) {
  const [genres, setGenres] = useState([])
  const [g, setG] = useState(0)
  const [err, setErr] = useState('')
  const [open, setOpen] = useState(false)
  const [draft, setDraft] = useState(null) // 시트에서 고르는 중인 곡 (선택 완료를 눌러야 적용)
  const { current, playing } = usePlayer()
  useEffect(() => {
    getMusic().then((r) => setGenres(r.genres)).catch(() => setErr('음악 목록을 불러오지 못했어요.'))
    return () => player.pause()
  }, [])
  const all = genres.flatMap((x) => x.tracks)
  const chosen = all.find((m) => m.id === value) || null
  const tracks = genres[g] ? genres[g].tracks : []
  const fmt = (s) => `${String(Math.floor(s / 60)).padStart(2, '0')}:${String(s % 60).padStart(2, '0')}`

  const openSheet = () => { setDraft(value); setOpen(true) }
  const close = () => { player.pause(); setOpen(false) }
  const done = () => { onChange(draft); close() }

  return (
    <>
      <div className="label">배경 음악</div>
      {err && <div className="field-err">{err}</div>}
      <div className="mu-card" role="button" tabIndex={0} onClick={openSheet} onKeyDown={(e) => e.key === 'Enter' && openSheet()}>
        <span className="mu-ico">
          <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="#8b6f55" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round"><path d="M4 9v6h4l5 4V5L8 9H4z" /><path d="M16.5 8.5a5 5 0 0 1 0 7" /></svg>
        </span>
        <span className="mu-text">
          <b>{chosen ? chosen.title : '음악 없음'}</b>
          <small>{chosen ? `${fmt(chosen.duration_seconds)} · ${autoplay ? '관람 시 자동 재생' : '자동 재생 꺼짐'}` : '눌러서 배경 음악을 골라요'}</small>
        </span>
        {chosen && (
          <button
            type="button"
            className={autoplay ? 'mu-toggle on' : 'mu-toggle'}
            role="switch"
            aria-checked={autoplay}
            aria-label="관람할 때 자동으로 재생"
            onClick={(e) => { e.stopPropagation(); onAutoplay(!autoplay) }}
          ><i /></button>
        )}
      </div>

      {open && (
        <div className="mu-dim" onClick={close}>
          <div className="mu-sheet" onClick={(e) => e.stopPropagation()}>
            <i className="mu-handle" />
            <div className="mu-head">
              <div>
                <b>배경 음악</b>
                <span>전시를 감상할 때 잔잔하게 재생돼요</span>
              </div>
              <button type="button" className="mu-x" onClick={close} aria-label="닫기">
                <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="#3a2e26" strokeWidth="2" strokeLinecap="round"><path d="M6 6l12 12M18 6L6 18" /></svg>
              </button>
            </div>

            {genres.length > 0 && (
              <div className="mu-chips">
                {genres.map((x, i) => (
                  <button key={x.code} type="button" className={g === i ? 'on' : ''} onClick={() => setG(i)}>{x.label}</button>
                ))}
              </div>
            )}

            <div className="mu-list">
              <div className={draft == null ? 'mu-row on' : 'mu-row'} onClick={() => { setDraft(null); player.pause() }}>
                <span className="mu-play mute">
                  <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="#8b6f55" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round"><path d="M4 9v6h4l5 4V5L8 9H4z" /><path d="M17 9l4 6M21 9l-4 6" /></svg>
                </span>
                <span className="mu-text"><b>음악 없음</b><small>조용히 감상하기</small></span>
                <span className={draft == null ? 'mu-radio on' : 'mu-radio'}>{draft == null && '✓'}</span>
              </div>
              {tracks.map((m) => {
                const sel = draft === m.id
                const isPlay = playing && current && current.id === m.id
                return (
                  <div key={m.id} className={sel ? 'mu-row on' : 'mu-row'} onClick={() => setDraft(m.id)}>
                    <button type="button" className={sel ? 'mu-play fill' : 'mu-play'} aria-label={isPlay ? '일시정지' : '미리듣기'} onClick={(e) => { e.stopPropagation(); player.toggle(toTrack(m)) }}>
                      {isPlay ? '❚❚' : '▶'}
                    </button>
                    <span className="mu-text"><b>{m.title}</b><small>{fmt(m.duration_seconds)}</small></span>
                    <span className={sel ? 'mu-radio on' : 'mu-radio'}>{sel && '✓'}</span>
                  </div>
                )
              })}
            </div>
            <div className="mu-credit">음악 제공 · Jamendo (CC 라이선스)</div>
            <button type="button" className="btn primary" style={{ width: '100%' }} onClick={done}>선택 완료</button>
          </div>
        </div>
      )}
    </>
  )
}

function Decorate() {
  const navigate = useNavigate()
  const [title, setTitle] = useState(() => {
    try { return JSON.parse(sessionStorage.getItem('exDraft') || '{}').title || '' } catch { return '' }
  })
  const [theme, setTheme] = useState('modern_white')
  const [bg, setBg] = useState('#ffffff')
  const [accent, setAccent] = useState('#8b6f55')
  const [font, setFont] = useState('sans')
  const layout = 'wall' // 배치는 하나로 통일 (세로로 쭉 내려가며 보기)
  const [cover, setCover] = useState('image_title')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const [step, setStep] = useState(1) // 1 테마·레이아웃 → 2 색상·글꼴·표지
  const [coverUrl, setCoverUrl] = useState('')
  const [musicId, setMusicId] = useState(null) // null = 음악 없음
  const [autoplay, setAutoplay] = useState(true)

  // 이미 꾸민 전시면 저장된 값을 불러와요
  useEffect(() => {
    const id = getExId()
    if (!id) return
    getExhibition(id)
      .then((e) => {
        if (e.title) setTitle(e.title)
        if (e.cover_image_url) setCoverUrl(mediaUrl(e.cover_image_url))
        const d = e.design
        if (d.theme) setTheme(d.theme)
        if (d.background_color) setBg(d.background_color.toLowerCase())
        if (d.accent_color) setAccent(d.accent_color.toLowerCase())
        if (d.font) setFont(d.font)
        if (d.cover_style) setCover(d.cover_style)
        setMusicId(d.music ? d.music.id : null)
        setAutoplay(d.music_autoplay !== false)
      })
      .catch(() => {})
  }, [])

  const dark = isDark(bg)
  const family = FONTS.find((f) => f.id === font).family
  const pickTheme = (t) => {
    setTheme(t.id)
    setBg(t.bg)
  }

  const save = async () => {
    await saveDesignStep({ theme, bg, font, layout, accent, coverStyle: cover, musicId, musicAutoplay: autoplay })
  }

  const draft = async () => {
    try {
      await save()
      setError('')
      navigate('/') // 임시저장하면 나가요
    } catch (err) {
      setError(err.message || '저장하지 못했어요.')
    }
  }

  const next = async () => {
    if (step === 1) {
      setStep(2)
      window.scrollTo(0, 0)
      return
    }
    setError('')
    setBusy(true)
    try {
      await save()
      navigate(`/exhibitions/${getExId()}/artworks`)
    } catch (err) {
      setError(err.message || '저장하지 못했어요.')
      setBusy(false)
    }
  }

  // 꾸미기 2단계 → 1단계, 1단계 → 이전 화면(기본 정보)
  const goBack = () => {
    if (step === 2) {
      setStep(1)
      window.scrollTo(0, 0)
    } else navigate(-1)
  }

  const frame = { background: 'rgba(120,120,120,.35)', borderRadius: 3 }
  const coverStrip = cover !== 'title_only' && (
    <div style={{ height: cover === 'image_full' ? 56 : 34, borderRadius: 6, background: coverUrl ? `url(${coverUrl}) center / cover` : 'linear-gradient(180deg, #8fa3c4, #2e4468)', marginBottom: 8 }} />
  )

  return (
    <div>
      <Header title="전시관 꾸미기" onBack={goBack} right={<button className="draft-btn" onClick={draft}>임시저장</button>} />
      <div className="steps">
        {[1, 2, 3, 4].map((n) => (
          <div key={n} className={n === 2 ? 'step on' : 'step'}>{n === 1 ? '✓' : n}</div>
        ))}
      </div>

      <div
        className="deco-preview"
        style={{ background: bg, color: dark ? '#f4ede3' : '#2d2a26', fontFamily: family, height: 'auto', minHeight: 170, transition: 'background .35s ease, color .35s ease' }}
      >
        {coverStrip}
        {cover !== 'image_full' && (
          <div className="deco-title" style={{ marginBottom: 4, display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
            <span>{title || '전시회 제목'}</span>
            <span style={{ fontSize: 10, fontWeight: 400, padding: '3px 8px', borderRadius: 999, background: 'rgba(255,255,255,.6)', color: '#8a7b6e', fontFamily: 'inherit' }}>실시간 미리보기</span>
          </div>
        )}
        <div style={{ width: 28, height: 3, borderRadius: 2, background: accent, marginBottom: 10 }} />
        {layout === 'wall' && (
          <div className="deco-frames"><span style={frame} /><span style={frame} /><span style={frame} /></div>
        )}
        {layout === 'grid' && (
          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 8 }}>
            {[0, 1, 2, 3].map((i) => <span key={i} style={{ ...frame, height: 40 }} />)}
          </div>
        )}
        {layout === 'slide' && (
          <div style={{ display: 'flex', gap: 8, marginRight: -16 }}>
            <span style={{ ...frame, flex: '0 0 72%', height: 64 }} />
            <span style={{ ...frame, flex: '0 0 72%', height: 64 }} />
          </div>
        )}
      </div>

      <div className="form">
        {step === 1 && (
          <>
        <div className="label">테마</div>
        <div className="grid2" style={{ padding: 0 }}>
          {THEMES.map((t) => (
            <button
              key={t.id}
              className={theme === t.id ? 'theme-card on' : 'theme-card'}
              style={{ background: t.bg, color: isDark(t.bg) ? '#fff' : '#2d2a26' }}
              onClick={() => pickTheme(t)}
            >
              {t.name}
            </button>
          ))}
        </div>


          </>
        )}

        {step === 2 && (
          <>
        <div className="label">배경색</div>
        <div className="swatches">
          {COLORS.map((c) => (
            <button key={c} className={bg === c ? 'swatch on' : 'swatch'} style={{ background: c }} onClick={() => setBg(c)} />
          ))}
        </div>

        <div className="label">강조색</div>
        <div className="swatches">
          {ACCENTS.map((c) => (
            <button key={c} className={accent === c ? 'swatch on' : 'swatch'} style={{ background: c }} onClick={() => setAccent(c)} />
          ))}
        </div>

        <div className="label">표지 스타일</div>
        <Chips items={COVERS} value={cover} onChange={setCover} />

        <div className="label">글꼴</div>
        <div className="two-col">
          {FONTS.map((f) => (
            <button key={f.id} className={font === f.id ? 'radio on' : 'radio'} style={{ fontFamily: f.family }} onClick={() => setFont(f.id)}>
              <div className="radio-label">{f.name}</div>
              <div className="ex-meta">{f.sub}</div>
            </button>
          ))}
        </div>

            <MusicPicker value={musicId} onChange={setMusicId} autoplay={autoplay} onAutoplay={setAutoplay} />
          </>
        )}

        {error && <div className="field-err">{error}</div>}
      </div>

      <div className="bottom-bar">
        <button type="button" className="btn secondary btn-prev" onClick={goBack} disabled={busy}>이전</button>
        <Button onClick={next} disabled={busy}>{step === 1 ? '다음 · 색상 / 글꼴 / 음악' : '다음 · 작품 등록'}</Button>
      </div>
    </div>
  )
}

export default Decorate
