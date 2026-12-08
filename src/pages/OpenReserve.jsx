import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import NavBar from '../components/NavBar'
import Button from '../components/Button'
import { getMe, scheduleExhibition, publishExhibition } from '../api'
import { getExId, clearFlow } from '../exhibitionFlow'
import { ddayOf, todayKST, tomorrowKST } from '../lib/kst'

// E4 오픈 예약 (작가)
function OpenReserve() {
  const navigate = useNavigate()
  const [mode, setMode] = useState('reserve')
  const [date, setDate] = useState(tomorrowKST())
  const [time, setTime] = useState('18:00')
  const [opts, setOpts] = useState({ notify: true, poster: true, live: true })
  const [followers, setFollowers] = useState(null)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const toggle = (k) => setOpts({ ...opts, [k]: !opts[k] })

  useEffect(() => {
    getMe().then((m) => setFollowers(m.follower_count ?? null)).catch(() => {})
  }, [])

  const opensAt = `${date}T${time}:00+09:00`
  const dday = date ? ddayOf(opensAt) : 0

  const rows = [
    { key: 'notify', t: '이웃에게 오픈 알림', d: followers != null ? `오픈 시각에 이웃 ${followers.toLocaleString()}명에게 알려요` : '오픈 시각에 이웃에게 알려요' },
    { key: 'poster', t: '오픈 전 포스터 공개', d: '오픈 전에는 포스터와 D-day만 보여요' },
    { key: 'live', t: '실시간 관람자 수 표시', d: "오픈 당일 '지금 N명 관람 중'을 보여요 (준비 중)" },
  ]

  const submit = async () => {
    const id = getExId()
    if (!id) { setError('작성 중인 전시가 없어요. 전시 만들기부터 진행해 주세요.'); return }
    setError('')
    setBusy(true)
    try {
      if (mode === 'reserve') {
        await scheduleExhibition(id, {
          opens_at: opensAt,
          notify_followers: opts.notify,
          show_poster_before_open: opts.poster,
          show_live_viewers: opts.live,
        })
      } else {
        await publishExhibition(id)
      }
      clearFlow()
      navigate('/publish/done', { state: { id: Number(id) } })
    } catch (err) {
      setError(err.message || '저장하지 못했어요.')
      setBusy(false)
    }
  }

  return (
    <div className="app no-tab reserve">
      <NavBar title="오픈 예약" />
      <div className="rs-body">
        <div className="rs-label">발행 방식</div>
        <div className="rs-modes">
          <button className={mode === 'now' ? 'on' : ''} onClick={() => setMode('now')}>
            <b>바로 발행</b><span>지금 바로 공개돼요</span>
          </button>
          <button className={mode === 'reserve' ? 'on' : ''} onClick={() => setMode('reserve')}>
            <b>오픈 예약</b><span>정한 시간에 공개돼요</span>
          </button>
        </div>

        {mode === 'reserve' && (
          <>
            <div className="rs-label">오픈 일시</div>
            <div className="rs-dt">
              <input type="date" value={date} min={todayKST()} onChange={(e) => setDate(e.target.value)} />
              <input type="time" value={time} onChange={(e) => setTime(e.target.value)} />
            </div>
            <div className="rs-hint"><b>{dday === 0 ? 'D-DAY' : `D-${dday}`}</b> 오픈 예정으로 표시돼요</div>

            <div className="rs-label">오픈 옵션</div>
            <div className="rs-opts">
              {rows.map((r) => (
                <div className="rs-row" key={r.key}>
                  <div><b>{r.t}</b><span>{r.d}</span></div>
                  <button className={opts[r.key] ? 'toggle on' : 'toggle'} onClick={() => toggle(r.key)}>
                    <span className="knob" />
                  </button>
                </div>
              ))}
            </div>
          </>
        )}
        {error && <div className="field-err">{error}</div>}
        <div className="up-fill" />
        <Button onClick={submit} disabled={busy || (mode === 'reserve' && !date)}>
          {busy ? '처리 중…' : mode === 'reserve' ? '오픈 예약하기' : '바로 발행하기'}
        </Button>
      </div>
    </div>
  )
}

export default OpenReserve
