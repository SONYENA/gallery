import { useState, useEffect, useRef } from 'react'
import { useNavigate, useLocation, useParams } from 'react-router-dom'
import { clearFlow, saveBasic } from '../exhibitionFlow'
import { uploadImage, mediaUrl, getExhibition, CATEGORY } from '../api'
import Header from '../components/Header'
import Button from '../components/Button'
import Modal from '../components/Modal'

const CATEGORIES = ['여행', '일상', '풍경', '인물', '스트릿', '음악', '전시·예술', '기타']
const EMPTY = { title: '', subtitle: '', category: '', startDate: '', endDate: '', place: '', intro: '', coverId: null, coverUrl: '' }

// 서버에 저장된 전시 → 입력 칸 (기존 전시의 기본 정보를 고칠 때)
function toForm(ex) {
  const p = ex.place
  return {
    ...EMPTY,
    editId: String(ex.id),
    title: ex.title || '',
    subtitle: ex.subtitle || '',
    category: ex.category === 'film' ? '스트릿' : CATEGORY[ex.category] || '',
    startDate: ex.start_date || '',
    endDate: ex.end_date || '',
    intro: ex.description || '',
    coverUrl: ex.cover_image_url || '',
    ...(p
      ? {
          place: p.name,
          placeId: p.id,
          placeAddress: p.road_address || p.address,
          placeRoad: p.road_address,
          placeJibun: p.address,
          placeLat: p.lat,
          placeLng: p.lng,
          placeMapUrl: p.map_url,
        }
      : {}),
  }
}

function ExhibitionCreate() {
  const navigate = useNavigate()
  const location = useLocation()
  // /exhibitions/:id/edit 로 들어오면 이미 있는 전시의 기본 정보를 고쳐요 (임시저장 전시, 발행한 전시 모두)
  const { id: editId } = useParams()
  const editing = Boolean(editId)
  // '새 전시회'로 들어온 경우에만 이전 작성 내용을 비워요 (장소 검색 갔다 오거나 새로고침해도 유지)
  useState(() => {
    if (location.state && location.state.fresh && sessionStorage.getItem('freshKey') !== location.key) {
      clearFlow()
      sessionStorage.setItem('freshKey', location.key)
    }
  })
  const [showExit, setShowExit] = useState(false)
  const [toast, setToast] = useState(false)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const fileRef = useRef(null)
  // 장소 검색 화면에 갔다 와도 입력한 내용이 남도록 임시 저장
  const [form, setForm] = useState(() => {
    try {
      const saved = JSON.parse(sessionStorage.getItem('exDraft') || '{}')
      // 고치는 중이면 같은 전시의 입력값만 이어 써요 (장소 검색에서 돌아온 경우). 다른 전시 값이 섞이지 않게.
      if (editing && saved.editId !== editId) return null
      // 새 전시 만들기에는 다른 전시를 고치던 값을 가져오지 않아요
      if (!editing && saved.editId) return EMPTY
      return { ...EMPTY, ...saved }
    } catch {
      return editing ? null : EMPTY
    }
  })

  // 고치기 화면에 처음 들어오면 서버에 저장된 내용으로 칸을 채워요
  useEffect(() => {
    if (!editing) return
    const fromManage = location.state && location.state.load
    if (form && !fromManage) return
    try { sessionStorage.setItem('exId', editId) } catch { /* 무시 */ }
    getExhibition(editId)
      .then((ex) => setForm(toForm(ex)))
      .catch((err) => setError(err.message || '전시회를 불러오지 못했어요.'))
    // 관리 화면에서 들어온 표시는 한 번만 써요 (장소 검색에서 돌아왔을 때 다시 불러오지 않게)
    if (fromManage) navigate(location.pathname, { replace: true, state: null })
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [editId])

  useEffect(() => {
    if (!form) return
    try { sessionStorage.setItem('exDraft', JSON.stringify(form)) } catch { /* 무시 */ }
  }, [form])

  const update = (key, value) => setForm({ ...form, [key]: value })
  const canNext = Boolean(form) && form.title.trim() !== '' && form.category !== ''

  const pickCover = async (e) => {
    const file = e.target.files && e.target.files[0]
    e.target.value = ''
    if (!file) return
    setError('')
    try {
      const img = await uploadImage(file)
      setForm((f) => ({ ...f, coverId: img.id, coverUrl: img.url }))
    } catch (err) {
      setError(err.message || '이미지를 올리지 못했어요.')
    }
  }

  const save = async () => {
    setError('')
    setBusy(true)
    try {
      await saveBasic(form)
      return true
    } catch (err) {
      setError(err.message || '저장하지 못했어요.')
      return false
    } finally {
      setBusy(false)
    }
  }

  const saveDraft = async () => {
    if (await save()) {
      setToast(true)
      setTimeout(() => navigate('/'), 700) // 저장되면 화면을 나가요
    }
  }

  const handleNext = async () => {
    if (await save()) navigate('/decorate')
  }

  const backToManage = () => {
    try { sessionStorage.removeItem('exDraft') } catch { /* 무시 */ }
    navigate(`/exhibitions/${editId}/manage`, { replace: true })
  }

  const saveEdit = async () => {
    if (await save()) {
      setToast(true)
      setTimeout(backToManage, 700)
    }
  }

  if (!form) return <p className="empty">{error || '불러오는 중…'}</p>

  return (
    <div>
      {editing ? (
        <Header title="기본 정보 수정" onBack={backToManage} />
      ) : (
        <Header
          title="새 전시회 만들기"
          onBack={() => setShowExit(true)}
          right={<button className="draft-btn" onClick={saveDraft}>임시저장</button>}
        />
      )}
      {toast && <div className="toast">{editing ? '✓ 저장되었어요' : '✓ 임시저장되었어요'}</div>}

      {!editing && (
        <div className="steps">
          {[1, 2, 3, 4].map((n) => (
            <div key={n} className={n === 1 ? 'step on' : 'step'}>
              {n}
            </div>
          ))}
        </div>
      )}

      <div className="form">
        <label className="label">전시회 제목 *</label>
        <input
          className="input"
          placeholder="전시회 제목을 입력해 주세요"
          value={form.title}
          onChange={(e) => update('title', e.target.value)}
        />

        <label className="label">부제목</label>
        <input
          className="input"
          placeholder="한 줄 소개를 입력해 주세요"
          value={form.subtitle}
          onChange={(e) => update('subtitle', e.target.value)}
        />

        <label className="label">카테고리 *</label>
        <div className="chip-row">
          {CATEGORIES.map((c) => (
            <button
              key={c}
              className={form.category === c ? 'chip active' : 'chip'}
              onClick={() => update('category', c)}
            >
              {c}
            </button>
          ))}
        </div>

        <label className="label">대표 이미지 *</label>
        <input ref={fileRef} type="file" accept="image/*" hidden onChange={pickCover} />
        <div
          className="upload-box"
          style={form.coverUrl ? { height: 220, background: `#f1ebe3 url(${mediaUrl(form.coverUrl)}) center / contain no-repeat`, color: '#fff', textShadow: '0 1px 3px rgba(0,0,0,.6)', alignItems: 'flex-end', paddingBottom: 8, border: 'none' } : undefined}
          onClick={() => fileRef.current && fileRef.current.click()}
        >
          {form.coverUrl ? '탭해서 변경' : '이미지 선택'}
        </div>

        <div className="two-col">
          <div>
            <label className="label">시작일</label>
            <input
              className="input"
              type="date"
              value={form.startDate}
              onChange={(e) => update('startDate', e.target.value)}
            />
          </div>
          <div>
            <label className="label">종료일</label>
            <input
              className="input"
              type="date"
              value={form.endDate}
              onChange={(e) => update('endDate', e.target.value)}
            />
          </div>
        </div>

        <label className="label">장소 (선택)</label>
        <input
          className="input"
          placeholder="전시 장소를 검색해 주세요"
          value={form.place}
          readOnly
          onClick={() => navigate('/places')}
        />

        <label className="label">전시 소개</label>
        <textarea
          className="input textarea"
          placeholder="전시에 대한 소개를 입력해 주세요"
          value={form.intro}
          onChange={(e) => update('intro', e.target.value)}
        />
      </div>

      {error && <div className="field-err" style={{ padding: '0 20px' }}>{error}</div>}
      <div className="bottom-bar">
        {editing ? (
          <Button onClick={saveEdit} disabled={!canNext || busy}>
            {busy ? '저장 중…' : '저장하기'}
          </Button>
        ) : (
          <Button onClick={handleNext} disabled={!canNext || busy}>
            {busy ? '저장 중…' : '다음 · 전시관 꾸미기'}
          </Button>
        )}
      </div>

      {showExit && (
        <Modal
          title="작성 중인 전시를 저장할까요?"
          desc="저장하지 않으면 작성한 내용이 사라져요."
        >
          <Button onClick={saveDraft}>임시저장하고 나가기</Button>
          <Button variant="secondary" onClick={() => navigate('/')}>
            저장하지 않고 나가기
          </Button>
          <button className="text-link" onClick={() => setShowExit(false)}>
            계속 작성하기
          </button>
        </Modal>
      )}
    </div>
  )
}

export default ExhibitionCreate
