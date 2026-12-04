import { useState, useEffect, useRef } from 'react'
import { useNavigate, useLocation } from 'react-router-dom'
import { clearFlow, saveBasic } from '../exhibitionFlow'
import { uploadImage, mediaUrl } from '../api'
import Header from '../components/Header'
import Button from '../components/Button'
import Modal from '../components/Modal'

const CATEGORIES = ['여행', '일상', '풍경', '인물', '스트릿', '음악', '전시·예술', '기타']

function ExhibitionCreate() {
  const navigate = useNavigate()
  const location = useLocation()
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
    const empty = { title: '', subtitle: '', category: '', startDate: '', endDate: '', place: '', intro: '', coverId: null, coverUrl: '' }
    try {
      return { ...empty, ...JSON.parse(sessionStorage.getItem('exDraft') || '{}') }
    } catch {
      return empty
    }
  })

  useEffect(() => {
    try { sessionStorage.setItem('exDraft', JSON.stringify(form)) } catch { /* 무시 */ }
  }, [form])

  const update = (key, value) => setForm({ ...form, [key]: value })
  const canNext = form.title.trim() !== '' && form.category !== ''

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

  return (
    <div>
      <Header
        title="새 전시회 만들기"
        onBack={() => setShowExit(true)}
        right={<button className="draft-btn" onClick={saveDraft}>임시저장</button>}
      />
      {toast && <div className="toast">✓ 임시저장되었어요</div>}

      <div className="steps">
        {[1, 2, 3, 4].map((n) => (
          <div key={n} className={n === 1 ? 'step on' : 'step'}>
            {n}
          </div>
        ))}
      </div>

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
        <Button onClick={handleNext} disabled={!canNext || busy}>
          {busy ? '저장 중…' : '다음 · 전시관 꾸미기'}
        </Button>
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
