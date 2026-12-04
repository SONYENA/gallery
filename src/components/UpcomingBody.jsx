import { useState } from 'react'
import Icon from './Icon'
import { useNavigate } from 'react-router-dom'
import { CATEGORY, mediaUrl, setOpenAlert, cancelOpenAlert, cancelSchedule } from '../api'
import { ddayOf, openLabel } from '../lib/kst'

const LOCKED = [
  'linear-gradient(180deg,#f5d180,#736b33)',
  'linear-gradient(180deg,#f2b280,#80594d)',
  'linear-gradient(180deg,#b2c7d9,#4d6680)',
]

// E3 화면 본문 — 서버 전시(오픈 예정)를 받아서 보여줘요
function UpcomingBody({ ex }) {
  const navigate = useNavigate()
  const op = ex.opening
  const [waiting, setWaiting] = useState(op ? op.is_waiting : false)
  const [count, setCount] = useState(op ? op.waiting_count : 0)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  const toggle = async () => {
    setBusy(true)
    setError('')
    try {
      const r = waiting ? await cancelOpenAlert(ex.id) : await setOpenAlert(ex.id)
      setWaiting(r.is_waiting)
      setCount(r.waiting_count)
    } catch (err) {
      setError(err.message || '처리하지 못했어요.')
    } finally {
      setBusy(false)
    }
  }

  const cancel = async () => {
    if (!window.confirm('오픈 예약을 취소할까요? 전시는 임시저장 상태로 돌아가요.')) return
    setBusy(true)
    try {
      await cancelSchedule(ex.id)
      navigate('/', { replace: true })
    } catch (err) {
      setError(err.message || '취소하지 못했어요.')
      setBusy(false)
    }
  }

  const cover = ex.cover_image_url ? `url(${mediaUrl(ex.cover_image_url)}) center / cover` : 'linear-gradient(180deg, #8fa3c4, #2e4468)'
  const locked = Math.min(3, ex.artwork_count || 0)

  return (
    <div className="up-body">
      <div className="up-poster">
        <div style={{ background: cover }} />
        <span className="up-ribbon">OPEN SOON</span>
      </div>
      {op && <div className="up-dday">{ddayOf(op.opens_at) === 0 ? 'D-DAY' : `D-${ddayOf(op.opens_at)}`}</div>}
      {op && <div className="up-date">{openLabel(op.opens_at)}</div>}
      <h1 className="up-title">{ex.title || '제목 없는 전시'}</h1>
      <div className="up-meta">{ex.owner.nickname} · {CATEGORY[ex.category] || '전시'} · 작품 {ex.artwork_count || 0}점</div>
      {ex.description && <p className="up-desc">{ex.description}</p>}
      {locked > 0 && (
        <div className="up-locked">
          {LOCKED.slice(0, locked).map((g) => (
            <div key={g} style={{ background: g }}>
              <span className="veil" />
              <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="#3a2e26" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round">
                <rect x="5" y="11" width="14" height="9" rx="2" /><path d="M8 11V8a4 4 0 0 1 8 0v3" />
              </svg>
            </div>
          ))}
        </div>
      )}
      <div className="up-wait">
        <Icon name="bell" size={13} /> {count.toLocaleString()}명이 오픈을 기다리고 있어요
      </div>
      {error && <div className="field-err">{error}</div>}
      <div className="up-fill" />
      {ex.is_owner ? (
        <>
          <p className="ex-meta" style={{ textAlign: 'center' }}>내 전시예요. 오픈 시각이 되면 자동으로 열려요.</p>
          <button className="btn secondary up-btn" onClick={cancel} disabled={busy}>오픈 예약 취소</button>
        </>
      ) : (
        <button className={waiting ? 'btn secondary up-btn' : 'btn primary up-btn'} onClick={toggle} disabled={busy}>
          <Icon name="bell" size={16} /> {waiting ? '알림 신청 완료 (취소)' : '오픈 알림 받기'}
        </button>
      )}
    </div>
  )
}

export default UpcomingBody
