import { useEffect, useState } from 'react'
import { useNavigate, useSearchParams } from 'react-router-dom'
import Header from '../components/Header'
import Button from '../components/Button'
import { uploadImage, createArtwork, updateArtwork, getArtwork, mediaUrl } from '../api'
import { getExId } from '../exhibitionFlow'

const MAX_TAGS = 10

// 사진 여러 장을 고른 경우: 올려 둔 사진을 하나씩 꺼내 같은 화면(D2)에서 진행해요
const readQueue = () => {
  try { return JSON.parse(sessionStorage.getItem('addQueue') || '[]') } catch { return [] }
}
const writeQueue = (q) => {
  try { sessionStorage.setItem('addQueue', JSON.stringify(q)) } catch { /* 무시 */ }
}

// D2 작품 추가 → "저장하고 꾸미기"로 D3 작품 꾸미기로 이어져요
function ArtworkAdd() {
  const navigate = useNavigate()
  const [params] = useSearchParams()
  const editId = params.get('edit') // /artworks/new?edit=작품번호 → 수정 모드
  const [queue, setQueue] = useState(() => (!params.get('edit') && params.get('q') ? readQueue() : []))
  const [qTotal] = useState(() => queue.length) // '1 / 3' 표시용
  const [form, setForm] = useState({ title: '', description: '', year: '2024', medium: '', size: '' })
  const [tags, setTags] = useState([])
  const [tagInput, setTagInput] = useState(null) // null이면 입력창 닫힘
  const [imageId, setImageId] = useState(null)
  const [preview, setPreview] = useState('')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const [exhibitionId, setExhibitionId] = useState(null)

  useEffect(() => {
    if (editId || !queue.length) return
    setImageId(queue[0].imageId)
    setPreview(mediaUrl(queue[0].url))
  }, [editId, queue])

  useEffect(() => {
    if (!editId) return
    getArtwork(editId)
      .then((a) => {
        setForm({
          title: a.title || '',
          description: a.description || '',
          year: a.year ? String(a.year) : '',
          medium: a.medium || '',
          size: a.width_cm && a.height_cm ? `${a.width_cm} × ${a.height_cm}` : '',
        })
        setTags(a.tags || [])
        setImageId(a.image.id)
        setPreview(mediaUrl(a.image.url))
        setExhibitionId(a.exhibition_id)
      })
      .catch((err) => setError(err.message || '작품을 불러오지 못했어요.'))
  }, [editId])

  const update = (key, value) => setForm((f) => ({ ...f, [key]: value }))
  const canSave = (form.title.trim() !== '' || queue.length > 0) && imageId && !busy // 여러 장일 땐 제목을 나중에 써도 돼요

  const pickImage = async (e) => {
    const file = e.target.files && e.target.files[0]
    if (!file) return
    setError('')
    setPreview(URL.createObjectURL(file))
    try {
      const img = await uploadImage(file)
      setImageId(img.id)
    } catch (err) {
      setPreview('')
      setImageId(null)
      setError(err.message || '이미지를 올리지 못했어요.')
    }
  }

  const addTag = () => {
    const t = (tagInput || '').replace(/^#+/, '').trim()
    if (t && !tags.includes(t) && tags.length < MAX_TAGS) setTags([...tags, t])
    setTagInput(null)
  }

  // goDecorate: true면 작품 꾸미기(D3)로, false면 작품 목록(D1)으로
  const save = async (goDecorate) => {
    const exId = editId ? exhibitionId : getExId()
    if (!exId) {
      setError('먼저 전시 기본 정보를 입력해 주세요.')
      return
    }
    const nums = (form.size.match(/\d+(\.\d+)?/g) || []).map(Number)
    setError('')
    setBusy(true)
    try {
      const body = {
        image_id: imageId,
        title: form.title.trim() || null,
        description: form.description.trim() || null,
        year: Number(form.year) || null,
        medium: form.medium.trim() || null,
        width_cm: nums[0] || null,
        height_cm: nums[1] || null,
        tags,
      }
      const art = editId ? await updateArtwork(editId, body) : await createArtwork(exId, body)
      if (!editId && queue.length) {
        // 다음 사진이 남았으면 이어서 진행해요
        const rest = queue.slice(1)
        writeQueue(rest)
        if (goDecorate) return navigate(`/artworks/${art.id}/frame${rest.length ? '?q=1' : ''}`)
        if (rest.length) {
          setQueue(rest)
          setForm({ title: '', description: '', year: '2024', medium: '', size: '' })
          setTags([])
          setBusy(false)
          return window.scrollTo(0, 0)
        }
        return navigate(`/exhibitions/${exId}/artworks`)
      }
      navigate(goDecorate ? `/artworks/${art.id}/frame` : `/exhibitions/${exId}/artworks`)
    } catch (err) {
      setError(err.message || '작품을 저장하지 못했어요.')
      setBusy(false)
    }
  }

  return (
    <div>
      <Header
        title={editId ? '작품 정보 수정' : queue.length ? `작품 추가 (${qTotal - queue.length + 1}/${qTotal})` : '작품 추가'}
        right={<button className="draft-btn" disabled={!canSave} onClick={() => save(false)}>{editId ? '저장' : queue.length ? '저장하고 다음' : '임시저장'}</button>}
      />

      <div className="form">
        <label
          className="upload-box tall"
          style={preview ? { backgroundImage: `url(${preview})`, backgroundSize: 'contain', backgroundRepeat: 'no-repeat', backgroundPosition: 'center', backgroundColor: '#f1ebe3', color: 'transparent', position: 'relative', height: 260 } : undefined}
        >
          {preview ? '' : '이미지 선택'}
          {preview && (
            <span style={{ position: 'absolute', top: 10, left: 10, background: 'rgba(255,255,255,.9)', color: '#3a2e26', fontSize: 12, padding: '5px 10px', borderRadius: 999 }}>
              사진 변경
            </span>
          )}
          <input type="file" accept="image/*" onChange={pickImage} style={{ display: 'none' }} />
        </label>

        <label className="label">작품 제목 *</label>
        <input className="input" placeholder="작품 제목" value={form.title} onChange={(e) => update('title', e.target.value)} />

        <label className="label">작품 설명</label>
        <textarea className="input textarea" placeholder="작품에 담긴 이야기를 적어주세요." value={form.description} onChange={(e) => update('description', e.target.value)} />

        <div className="two-col">
          <div>
            <label className="label">제작 연도</label>
            <input className="input" value={form.year} onChange={(e) => update('year', e.target.value)} />
          </div>
          <div>
            <label className="label">기법 / 재료</label>
            <input className="input" placeholder="디지털 사진" value={form.medium} onChange={(e) => update('medium', e.target.value)} />
          </div>
        </div>

        <label className="label">크기(cm)</label>
        <input className="input" placeholder="가로 × 세로" value={form.size} onChange={(e) => update('size', e.target.value)} />

        <label className="label">태그</label>
        <div className="chip-row">
          {tags.map((t) => (
            <button key={t} type="button" className="chip" onClick={() => setTags(tags.filter((x) => x !== t))}>
              # {t}
            </button>
          ))}
          {tagInput === null ? (
            tags.length < MAX_TAGS && (
              <button type="button" className="chip active" onClick={() => setTagInput('')}>+ 추가</button>
            )
          ) : (
            <input
              autoFocus
              className="input"
              style={{ width: 110, padding: '6px 12px' }}
              placeholder="태그"
              value={tagInput}
              maxLength={20}
              onChange={(e) => setTagInput(e.target.value)}
              onBlur={addTag}
              onKeyDown={(e) => e.key === 'Enter' && !e.nativeEvent.isComposing && addTag()}
            />
          )}
        </div>

        {error && <div className="field-err">{error}</div>}
      </div>

      <div className="bottom-bar">
        <Button onClick={() => save(true)} disabled={!canSave}>{editId ? '저장하고 꾸미기' : '✧ 저장하고 꾸미기'}</Button>
      </div>
    </div>
  )
}

export default ArtworkAdd
