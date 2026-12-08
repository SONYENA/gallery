import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import NavBar from '../components/NavBar'
import Icon from '../components/Icon'
import { recommendExhibitions } from '../api'

// 화면 이름 → 서버 코드
const MOODS = [
  ['차분한', 'calm'], ['따뜻한', 'warm'], ['감성적인', 'emotional'],
  ['활기찬', 'lively'], ['빈티지한', 'vintage'], ['모던한', 'modern'],
]

// 07 AI 전시 추천 입력
function AIInput() {
  const navigate = useNavigate()
  const [text, setText] = useState('')
  const [moods, setMoods] = useState([])
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  const toggle = (c) => setMoods(moods.includes(c) ? moods.filter((x) => x !== c) : [...moods, c])

  const submit = async () => {
    if (busy) return // AI 사용량 보호: 결과가 올 때까지 한 번만
    setBusy(true)
    setError('')
    try {
      const r = await recommendExhibitions({ query: text.trim(), moods })
      navigate('/ai/result', { state: { query: text.trim(), moods, source: r.source, items: r.items } })
    } catch (e) {
      setError(e.message)
      setBusy(false)
    }
  }

  return (
    <div className="app no-tab">
      <NavBar title="AI 전시 추천" />
      <div className="ai-body">
        <p className="ai-guide">원하는 전시의 분위기나 주제,<br />키워드를 입력해 주세요.<br />AI가 어울리는 전시를 추천해드려요.</p>
        <h2 className="ai-q">어떤 전시를 원하시나요?</h2>
        <textarea className="ai-text" maxLength={100} placeholder="예) 여름 바다, 따뜻한 감성, 잔잔한 일상 기록 등" value={text} onChange={(e) => setText(e.target.value)} />
        <h3 className="ai-sub">원하는 분위기 (선택)</h3>
        <div className="ai-moods">
          {MOODS.map(([label, code]) => (
            <button key={code} className={moods.includes(code) ? 'mood on' : 'mood'} onClick={() => toggle(code)}>{label}</button>
          ))}
        </div>
        {error && <p className="empty" style={{ color: '#c0392b' }}>{error}</p>}
        <div className="up-fill" />
        <button className="btn primary ai-go" onClick={submit} disabled={busy || (!text.trim() && moods.length === 0)}>
          <Icon name="spark" size={18} /> {busy ? '추천을 찾는 중…' : '추천받기'}
        </button>
      </div>
    </div>
  )
}

export default AIInput
