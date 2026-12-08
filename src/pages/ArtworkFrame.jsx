import { useEffect, useState } from 'react'
import { useNavigate, useParams, useSearchParams } from 'react-router-dom'
import Header from '../components/Header'
import Button from '../components/Button'
import { getArtwork, saveArtworkStyle, deleteArtwork, mediaUrl } from '../api'

const FRAMES = [
  { id: 'none', name: '없음', color: 'transparent' },
  { id: 'black', name: '블랙', color: '#222' },
  { id: 'wood', name: '우드', color: '#8b5e3c' },
  { id: 'gold', name: '골드', color: '#c9a227' },
]
const MATS = [
  { id: 'none', name: '없음', px: 0 },
  { id: 'narrow', name: '좁게', px: 8 },
  { id: 'normal', name: '보통', px: 22 },
  { id: 'wide', name: '넓게', px: 40 },
]
const CAPTIONS = [
  { id: 'bottom', name: '하단' },
  { id: 'right', name: '우측' },
  { id: 'hidden', name: '숨김' },
]
const SIZES = [
  { id: 'small', name: '작게', w: '58%', h: 150 },
  { id: 'medium', name: '보통', w: '80%', h: 210 },
  { id: 'large', name: '크게', w: '100%', h: 280 },
]
const DEFAULTS = { frame: 'none', mat: 'none', caption_position: 'bottom', display_size: 'medium', spotlight: false }

function Group({ label, items, value, onChange }) {
  return (
    <>
      <div className="label">{label}</div>
      <div className="chip-row">
        {items.map((i) => (
          <button key={i.id} className={value === i.id ? 'chip active' : 'chip'} onClick={() => onChange(i.id)}>
            {i.name}
          </button>
        ))}
      </div>
    </>
  )
}

// D3 작품 꾸미기 — 적용하면 작품 목록(D1)으로 돌아가요
function ArtworkFrame() {
  const { id } = useParams()
  const navigate = useNavigate()
  const inQueue = useSearchParams()[0].get('q') === '1'
  const [art, setArt] = useState(null)
  const [style, setStyle] = useState(DEFAULTS)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  useEffect(() => {
    getArtwork(id)
      .then((a) => {
        setArt(a)
        setStyle({ ...DEFAULTS, ...a.style })
      })
      .catch((err) => setError(err.message || '작품을 불러오지 못했어요.'))
  }, [id])

  const set = (key, value) => setStyle((s) => ({ ...s, [key]: value }))
  const frame = FRAMES.find((f) => f.id === style.frame) || FRAMES[0]
  const mat = MATS.find((m) => m.id === style.mat) || MATS[0]
  const size = SIZES.find((s) => s.id === style.display_size) || SIZES[1]
  // 사진을 여러 장 추가하는 중이면 다음 사진의 '작품 추가'로 이어가요
  const backToList = () => {
    let rest = []
    // '여러 장 추가' 중에 온 경우(?q=1)에만 남은 사진으로 이어가요 (옛 기록이 새 전시에 끼어들지 않게)
    if (inQueue) { try { rest = JSON.parse(sessionStorage.getItem('addQueue') || '[]') } catch { /* 무시 */ } }
    if (rest.length) return navigate('/artworks/new?q=1')
    return navigate(art ? `/exhibitions/${art.exhibition_id}/artworks` : -1)
  }

  const apply = async () => {
    setError('')
    setBusy(true)
    try {
      await saveArtworkStyle(id, style)
      backToList()
    } catch (err) {
      setError(err.message || '저장하지 못했어요.')
      setBusy(false)
    }
  }

  const remove = async () => {
    if (!window.confirm('이 작품을 삭제할까요?')) return
    try {
      await deleteArtwork(id)
      backToList()
    } catch (err) {
      setError(err.message || '삭제하지 못했어요.')
    }
  }

  const caption = art && style.caption_position !== 'hidden' && (
    <div className="ex-meta" style={{ textAlign: style.caption_position === 'right' ? 'left' : 'center', marginTop: 8 }}>
      {art.title || '무제'}
      <br />
      {[art.year, art.medium].filter(Boolean).join(', ')}
    </div>
  )

  return (
    <div>
      <Header title="작품 꾸미기" onBack={backToList} />
      <div className="frame-stage">
        <div style={{ display: 'flex', flexDirection: style.caption_position === 'right' ? 'row' : 'column', alignItems: 'center', justifyContent: 'center', gap: 10, width: '100%' }}>
          <div
            className="frame-box"
            style={{
              boxSizing: 'border-box',
              flexShrink: 0,
              maxWidth: size.w,
              border: `8px solid ${frame.color}`,
              padding: mat.px,
              boxShadow: style.spotlight ? '0 14px 40px -8px rgba(255, 220, 150, .5), 0 6px 16px rgba(0,0,0,.2)' : 'none',
            }}
          >
            {art ? (
              <img src={mediaUrl(art.image.url)} alt={art.title || '무제'} style={{ display: 'block', width: 'auto', height: 'auto', maxWidth: '100%', maxHeight: size.h, margin: '0 auto' }} />
            ) : (
              <div className="frame-art" />
            )}
          </div>
          {caption}
        </div>
      </div>

      <div className="form">
        <Group label="액자" items={FRAMES} value={style.frame} onChange={(v) => set('frame', v)} />
        <Group label="매트 여백" items={MATS} value={style.mat} onChange={(v) => set('mat', v)} />
        <Group label="캡션 위치" items={CAPTIONS} value={style.caption_position} onChange={(v) => set('caption_position', v)} />
        <Group label="작품 크기" items={SIZES} value={style.display_size} onChange={(v) => set('display_size', v)} />
        <div className="toggle-row">
          <span>스포트라이트 조명</span>
          <button className={style.spotlight ? 'toggle on' : 'toggle'} onClick={() => set('spotlight', !style.spotlight)}>
            <span className="knob" />
          </button>
        </div>
        <div style={{ display: 'flex', justifyContent: 'space-between', marginTop: 12 }}>
          <button className="text-link" onClick={() => setStyle(DEFAULTS)}>초기화</button>
          <button className="text-link" style={{ color: '#bf4740' }} onClick={remove}>작품 삭제</button>
        </div>
        {error && <div className="field-err">{error}</div>}
      </div>

      <div className="bottom-bar">
        <Button onClick={apply} disabled={busy || !art}>적용하기</Button>
      </div>
    </div>
  )
}

export default ArtworkFrame
