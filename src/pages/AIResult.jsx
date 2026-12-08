import { useState } from 'react'
import { Navigate, useLocation, useNavigate } from 'react-router-dom'
import NavBar from '../components/NavBar'
import Icon from '../components/Icon'
import { mediaUrl, recommendExhibitions } from '../api'

const FALLBACK = 'linear-gradient(180deg, #e8ddd0, #c2aa92)'

// 08 AI 추천 결과
function AIResult() {
  const navigate = useNavigate()
  const st = useLocation().state
  const [items, setItems] = useState(st ? st.items : [])
  const [source, setSource] = useState(st ? st.source : 'ai')
  const [seen, setSeen] = useState(st ? st.items.map((r) => r.exhibition.id) : []) // 이미 보여 준 전시
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [picked, setPicked] = useState(null) // 고른 전시 id (테두리 표시)
  const [toast, setToast] = useState('')

  if (!st) return <Navigate to="/ai" replace />

  // 다시 추천받기: 이미 본 전시는 빼고 새로 받아요
  const again = async () => {
    if (busy) return
    setBusy(true)
    setError('')
    try {
      const r = await recommendExhibitions({ query: st.query, moods: st.moods, excludeIds: seen })
      if (r.items.length === 0) setError('더 추천할 전시가 없어요. 다른 키워드로 찾아보세요.')
      else {
        setItems(r.items)
        setPicked(null)
        setSource(r.source)
        setSeen([...seen, ...r.items.map((x) => x.exhibition.id)])
      }
    } catch (e) {
      setError(e.message)
    } finally {
      setBusy(false)
    }
  }

  const go = () => {
    if (picked == null) {
      setToast('전시회를 선택해주세요')
      setTimeout(() => setToast(''), 2000)
      return
    }
    navigate(`/exhibitions/${picked}/intro`)
  }

  return (
    <div className="app no-tab">
      {toast && <div className="toast">{toast}</div>}
      <NavBar title="AI 추천 결과" />
      <div className="air-body">
        <p className="ai-guide">입력하신 취향에 맞춰<br />{source === 'ai' ? 'AI가 추천한' : '찾아 본'} 전시 목록이에요.</p>
        {source === 'keyword' && <p className="sr-note">지금은 AI를 쓸 수 없어서 단어로 찾았어요.</p>}
        {items.length === 0 && <p className="empty">맞는 전시를 찾지 못했어요. 다른 키워드로 다시 찾아보세요.</p>}
        {items.map(({ exhibition: ex, reason }) => (
          <button key={ex.id} className={picked === ex.id ? 'air-item on' : 'air-item'} onClick={() => setPicked(ex.id)} aria-pressed={picked === ex.id}>
            <div className="air-cover" style={{ background: ex.cover_image_url ? `url(${mediaUrl(ex.cover_image_url)}) center / cover` : FALLBACK }} />
            <div className="air-info">
              <b>{ex.title || '제목 없는 전시'}</b>
              <span>{reason}</span>
              {ex.like_count != null && <em><Icon name="heart" size={14} /> {ex.like_count.toLocaleString()}</em>}
            </div>
          </button>
        ))}
        {error && <p className="empty">{error}</p>}
        <div className="up-fill" />
        <button className="btn secondary air-btn" onClick={items.length ? again : () => navigate('/ai')} disabled={busy}>
          {busy ? '찾는 중…' : items.length ? '다시 추천받기' : '다시 입력하기'}
        </button>
        {items.length > 0 && (
          <button className="btn primary air-btn" onClick={go}>전시 보러가기</button>
        )}
      </div>
    </div>
  )
}

export default AIResult
