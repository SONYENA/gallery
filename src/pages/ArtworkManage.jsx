import { useEffect, useRef, useState } from 'react'
import { useNavigate, useParams } from 'react-router-dom'
import Header from '../components/Header'
import Button from '../components/Button'
import { getExhibition, listArtworks, mediaUrl, uploadImage, updateArtwork, saveArtworkStyle, deleteArtwork } from '../api'

const OPTS = {
  frame: { label: '액자', items: [['none', '없음'], ['black', '블랙'], ['wood', '우드'], ['gold', '골드']] },
  mat: { label: '매트 여백', items: [['none', '없음'], ['narrow', '좁게'], ['normal', '보통'], ['wide', '넓게']] },
  caption_position: { label: '캡션 위치', items: [['bottom', '하단'], ['right', '우측'], ['hidden', '숨김']] },
  display_size: { label: '작품 크기', items: [['small', '작게'], ['medium', '보통'], ['large', '크게']] },
}
const STYLE_KEYS = ['frame', 'mat', 'caption_position', 'display_size', 'spotlight']
const INFO_KEYS = ['title', 'description', 'year', 'medium']
const label = (key, v) => (OPTS[key].items.find((i) => i[0] === v) || [v, v])[1]
const summary = (e) =>
  `${e.frame === 'none' ? '액자 없음' : `액자 ${label('frame', e.frame)}`} · 매트 ${label('mat', e.mat)} · 캡션 ${label('caption_position', e.caption_position)}${e.spotlight ? ' · 조명' : ''}`

const toEdit = (w) => ({
  title: w.title || '',
  description: w.description || '',
  year: w.year ? String(w.year) : '',
  medium: w.medium || '',
  ...Object.fromEntries(STYLE_KEYS.map((k) => [k, w.style[k]])),
})

// 스타일 선택 한 줄
function StyleRows({ value, onChange, only }) {
  return (
    <>
      {Object.keys(OPTS).map((k) => (
        <div key={k} style={{ marginBottom: 8 }}>
          <div className="ex-meta" style={{ marginBottom: 4 }}>{OPTS[k].label}</div>
          <div className="chip-row">
            {OPTS[k].items.map(([id, name]) => (
              <button key={id} className={value[k] === id ? 'chip active' : 'chip'} onClick={() => onChange(k, id)}>{name}</button>
            ))}
          </div>
        </div>
      ))}
      <div className="toggle-row" style={{ padding: '4px 0' }}>
        <span>스포트라이트 조명</span>
        <button className={value.spotlight ? 'toggle on' : 'toggle'} onClick={() => onChange('spotlight', !value.spotlight)}>
          <span className="knob" />
        </button>
      </div>
    </>
  )
}

// D1 작품 관리 · 작품 목록 + 사진 여러 장 한번에 추가
function ArtworkManage() {
  const { id } = useParams()
  const navigate = useNavigate()
  const [ex, setEx] = useState(null)
  const [works, setWorks] = useState([])
  const [error, setError] = useState('')
  const [saving, setSaving] = useState(false)
  const [upload, setUpload] = useState(null) // { done, total } 사진 올리는 중
  const [edits, setEdits] = useState({}) // 작품 id → 고치는 중인 내용
  const [open, setOpen] = useState(null) // 스타일 펼친 작품
  const [allOpen, setAllOpen] = useState(false)
  const [bulk, setBulk] = useState({ frame: 'none', mat: 'none', caption_position: 'bottom', display_size: 'medium', spotlight: false })
  const fileRef = useRef(null)

  const reload = () =>
    listArtworks(id)
      .then((r) => {
        setWorks(r.items)
        setEdits(Object.fromEntries(r.items.map((w) => [w.id, toEdit(w)])))
      })
      .catch(() => {})

  const changedKeys = (w) => {
    const e = edits[w.id]
    if (!e) return { info: false, style: false }
    const o = toEdit(w)
    return { info: INFO_KEYS.some((k) => e[k] !== o[k]), style: STYLE_KEYS.some((k) => e[k] !== o[k]) }
  }
  const dirty = works.filter((w) => { const c = changedKeys(w); return c.info || c.style })
  const setField = (wid, key, value) => setEdits((m) => ({ ...m, [wid]: { ...m[wid], [key]: value } }))
  const applyAll = (key, value) => {
    setBulk((b) => ({ ...b, [key]: value }))
    setEdits((m) => Object.fromEntries(Object.entries(m).map(([k, e]) => [k, { ...e, [key]: value }])))
  }

  const saveEdits = async () => {
    setError('')
    setSaving(true)
    let failed = 0
    for (const w of dirty) {
      const e = edits[w.id]
      const c = changedKeys(w)
      try {
        if (c.info) {
          await updateArtwork(w.id, {
            title: e.title.trim() || null,
            description: e.description.trim() || null,
            year: Number(e.year) || null,
            medium: e.medium.trim() || null,
          })
        }
        if (c.style) await saveArtworkStyle(w.id, Object.fromEntries(STYLE_KEYS.map((k) => [k, e[k]])))
      } catch {
        failed += 1
      }
    }
    setSaving(false)
    if (failed) setError(`${failed}점은 저장하지 못했어요. 다시 눌러 주세요.`)
    reload()
  }

  const removeWork = async (w) => {
    if (!window.confirm(`'${w.title}' 작품을 삭제할까요?`)) return
    try {
      await deleteArtwork(w.id)
      reload()
    } catch (err) {
      setError(err.message || '삭제하지 못했어요.')
    }
  }

  useEffect(() => {
    try { sessionStorage.setItem('exId', String(id)); sessionStorage.removeItem('addQueue') } catch { /* 무시 */ }
    getExhibition(id).then(setEx).catch((err) => setError(err.message || '전시회를 찾을 수 없어요.'))
    reload()
  }, [id])

  // 사진을 여러 장 고르면 올린 뒤, 사진마다 '작품 추가(D2)' 화면을 차례로 진행해요
  const pick = async (e) => {
    const files = Array.from(e.target.files || [])
    e.target.value = ''
    if (!files.length) return
    setError('')
    setUpload({ done: 0, total: files.length })
    const queue = []
    let failed = 0
    for (const f of files) {
      try {
        const img = await uploadImage(f)
        queue.push({ imageId: img.id, url: img.url })
      } catch {
        failed += 1
      }
      setUpload((u) => ({ ...u, done: u.done + 1 }))
    }
    setUpload(null)
    if (failed) setError(`${failed}장은 올리지 못했어요.`)
    if (!queue.length) return
    try { sessionStorage.setItem('addQueue', JSON.stringify(queue)) } catch { /* 무시 */ }
    navigate('/artworks/new?q=1')
  }

  const box = { background: '#fff', border: '1px solid var(--line)', borderRadius: 14 }

  return (
    <div>
      <Header title="작품 관리" />
      <div className="pad">
        <div style={{ ...box, display: 'flex', alignItems: 'center', gap: 12, padding: 10, marginBottom: 14 }}>
          <div
            style={{ width: 44, height: 44, borderRadius: 8, background: ex && ex.cover_image_url ? `url(${mediaUrl(ex.cover_image_url)}) center / cover` : 'linear-gradient(180deg, #e8ddd0, #c2aa92)' }}
          />
          <div style={{ flex: 1 }}>
            <div className="ex-meta">현재 전시회</div>
            <div className="ex-title" style={{ margin: 0 }}>{ex ? ex.title || '제목 없는 전시' : ''}</div>
          </div>
        </div>

        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 10 }}>
          <div className="label" style={{ margin: 0 }}>작품 {works.length}점</div>
          <button className="chip" onClick={() => navigate('/compose')}>⠿ 순서 관리</button>
        </div>

        {error && <div className="field-err">{error}</div>}
        {works.length === 0 && !error && <p className="empty">아직 작품이 없어요. 아래 버튼으로 사진을 추가해 보세요.</p>}

        {works.length > 1 && (
          <div style={{ ...box, padding: 12, marginBottom: 12, background: '#fbf7f1' }}>
            <button className="text-link" style={{ width: '100%', textAlign: 'left', fontWeight: 700 }} onClick={() => setAllOpen(!allOpen)}>
              ✧ 모든 작품 스타일 한번에 바꾸기 {allOpen ? '▴' : '▾'}
            </button>
            {allOpen && <div style={{ marginTop: 10 }}><StyleRows value={bulk} onChange={applyAll} /></div>}
          </div>
        )}

        {works.map((w) => {
          const e = edits[w.id]
          if (!e) return null
          const c = changedKeys(w)
          return (
            <div key={w.id} style={{ ...box, padding: 10, marginBottom: 10, borderColor: c.info || c.style ? 'var(--brown)' : 'var(--line)' }}>
              <div style={{ display: 'flex', gap: 10 }}>
                <div style={{ width: 72, height: 72, borderRadius: 8, flexShrink: 0, background: `#f1ebe3 url(${mediaUrl(w.image.url)}) center / contain no-repeat` }} />
                <div style={{ flex: 1, minWidth: 0 }}>
                  <input className="input" placeholder="작품 제목 (비우면 '무제')" value={e.title} onChange={(ev) => setField(w.id, 'title', ev.target.value)} />
                  <textarea className="input textarea short" style={{ marginTop: 6 }} placeholder="캡션 · 작품 설명" value={e.description} onChange={(ev) => setField(w.id, 'description', ev.target.value)} />
                </div>
                <button className="icon-btn" aria-label="작품 삭제" onClick={() => removeWork(w)} style={{ alignSelf: 'flex-start' }}>✕</button>
              </div>
              <div style={{ display: 'flex', gap: 6, marginTop: 6 }}>
                <input className="input" style={{ width: 70 }} placeholder="연도" inputMode="numeric" value={e.year} onChange={(ev) => setField(w.id, 'year', ev.target.value)} />
                <input className="input" placeholder="기법 / 재료" value={e.medium} onChange={(ev) => setField(w.id, 'medium', ev.target.value)} />
              </div>
              <button className="text-link" style={{ width: '100%', textAlign: 'left', marginTop: 8, color: 'var(--brown)' }} onClick={() => setOpen(open === w.id ? null : w.id)}>
                {summary(e)} {open === w.id ? '▴' : '▾'}
              </button>
              {open === w.id && <div style={{ marginTop: 8 }}><StyleRows value={e} onChange={(k, v) => setField(w.id, k, v)} /></div>}
            </div>
          )
        })}
        <div style={{ height: 150 }} />
      </div>

      <input ref={fileRef} type="file" accept="image/*" multiple hidden onChange={pick} />
      <div className="bottom-bar" style={{ flexDirection: 'column', gap: 8 }}>
        {dirty.length > 0 ? (
          <Button onClick={saveEdits} disabled={saving}>{saving ? '저장 중…' : `변경사항 저장 (${dirty.length}점)`}</Button>
        ) : (
          <>
            <Button onClick={() => fileRef.current && fileRef.current.click()} disabled={!!upload}>
              {upload ? `올리는 중… ${upload.done}/${upload.total}` : '🖼 사진 여러 장 한번에 추가'}
            </Button>
            <Button variant="secondary" onClick={() => navigate(`/exhibitions/${id}?preview=1`)} disabled={works.length === 0}>작품 완료 · 전시 미리보기</Button>
            <button className="text-link" onClick={() => navigate('/artworks/new')}>＋ 한 점씩 자세히 추가</button>
          </>
        )}
      </div>
    </div>
  )
}

export default ArtworkManage
