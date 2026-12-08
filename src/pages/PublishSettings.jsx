import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import Header from '../components/Header'
import Button from '../components/Button'
import { getExhibition, getPublishCheck, saveSettings } from '../api'
import { getExId, publishFlow, clearFlow } from '../exhibitionFlow'

const S = { fill: 'none', stroke: 'currentColor', strokeWidth: 1.6, strokeLinecap: 'round', strokeLinejoin: 'round' }
const ICONS = {
  public: <svg width="20" height="20" viewBox="0 0 24 24" {...S}><circle cx="12" cy="12" r="9" /><path d="M3 12h18M12 3c3 3 3 15 0 18M12 3c-3 3-3 15 0 18" /></svg>,
  followers: <svg width="20" height="20" viewBox="0 0 24 24" {...S}><circle cx="9" cy="8" r="3.5" /><path d="M2.5 20c0-3.6 2.9-6 6.5-6s6.5 2.4 6.5 6M16 4.5a3.5 3.5 0 0 1 0 7M18 14.5c2 .7 3.5 2.4 3.5 5.5" /></svg>,
  link: <svg width="20" height="20" viewBox="0 0 24 24" {...S}><path d="M10 14a4 4 0 0 0 5.7 0l3-3a4 4 0 0 0-5.7-5.7l-1 1M14 10a4 4 0 0 0-5.7 0l-3 3a4 4 0 0 0 5.7 5.7l1-1" /></svg>,
  private: <svg width="20" height="20" viewBox="0 0 24 24" {...S}><rect x="5" y="11" width="14" height="9" rx="2" /><path d="M8 11V8a4 4 0 0 1 8 0v3" /></svg>,
}

const VISIBILITY = [
  { value: 'public', label: '전체 공개', desc: '누구나 검색하고 관람할 수 있어요' },
  { value: 'followers', label: '이웃 공개', desc: '나를 이웃으로 추가한 사람만 볼 수 있어요' },
  { value: 'link', label: '링크 공개', desc: '링크를 아는 사람만 볼 수 있어요' },
  { value: 'private', label: '나만 보기', desc: '비공개 · 나만 볼 수 있어요' },
]
const STEPS = ['기본 정보', '전시관 꾸미기', '작품 등록', '공개 설정']

function Toggle({ label, on, onChange }) {
  return (
    <div className="toggle-row">
      <span>{label}</span>
      <button className={on ? 'toggle on' : 'toggle'} onClick={() => onChange(!on)}>
        <span className="knob" />
      </button>
    </div>
  )
}

// D6 공개 설정
function PublishSettings() {
  const navigate = useNavigate()
  const [visibility, setVisibility] = useState('public')
  const [options, setOptions] = useState({
    allowGuestbook: true,
    showLikes: true,
    allowComments: true,
    allowSave: false,
    autoPrivate: true,
  })
  const [check, setCheck] = useState(null)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  const setOption = (key, value) => setOptions((o) => ({ ...o, [key]: value }))

  // 이미 설정한 전시면 저장된 값을 불러오고, 발행 전 확인은 서버에서 가져와요
  useEffect(() => {
    const id = getExId()
    if (!id) return
    getExhibition(id)
      .then((e) => {
        const s = e.settings
        if (s && s.visibility) {
          setVisibility(s.visibility)
          setOptions((o) => ({
            ...o,
            allowGuestbook: s.allow_guestbook,
            allowComments: s.allow_artwork_comments ?? true,
            showLikes: s.show_like_count,
            allowSave: s.allow_save_share,
            autoPrivate: s.auto_close_after_end,
          }))
        }
      })
      .catch(() => {})
    getPublishCheck(id).then(setCheck).catch(() => {})
  }, [])

  const saveOnly = async () => {
    try {
      await saveSettings(getExId(), {
        visibility,
        allow_guestbook: options.allowGuestbook,
        allow_artwork_comments: options.allowComments,
        show_like_count: options.showLikes,
        allow_save_share: options.allowSave,
        auto_close_after_end: options.autoPrivate,
      })
      setError('')
      navigate('/') // 임시저장하면 나가요
    } catch (err) {
      setError(err.message || '저장하지 못했어요.')
    }
  }

  // 오픈 예약으로 넘어가기 전에 지금 고른 공개 설정을 저장해요
  const goReserve = async () => {
    try {
      await saveSettings(getExId(), {
        visibility: visibility === 'neighbor' ? 'followers' : visibility,
        allow_guestbook: options.allowGuestbook,
        allow_artwork_comments: options.allowComments,
        show_like_count: options.showLikes,
        allow_save_share: options.allowSave,
        auto_close_after_end: options.autoPrivate,
      })
      navigate('/publish/reserve')
    } catch (err) {
      setError(err.message || '저장하지 못했어요.')
    }
  }

  const handlePublish = async () => {
    setError('')
    setBusy(true)
    try {
      const ex = await publishFlow(visibility, options)
      clearFlow()
      navigate('/publish/done', { state: { id: ex.id } })
    } catch (err) {
      setError(err.message || '발행하지 못했어요.')
      setBusy(false)
    }
  }

  return (
    <div>
      <Header title="공개 설정" right={<button className="draft-btn" onClick={saveOnly}>임시저장</button>} />

      <div className="steps">
        {[1, 2, 3, 4].map((n) => (
          <div key={n} className={n === 4 ? 'step on' : 'step'}>{n < 4 ? '✓' : n}</div>
        ))}
      </div>
      <div style={{ display: 'flex', justifyContent: 'space-between', padding: '0 20px', margin: '-6px 0 12px', fontSize: 11, color: 'var(--sub)' }}>
        {STEPS.map((s, i) => <span key={s} style={i === 3 ? { fontWeight: 700, color: 'var(--text)' } : undefined}>{s}</span>)}
      </div>

      <div className="form">
        <div className="label">공개 범위</div>
        <div className="radio-list">
          {VISIBILITY.map((v) => (
            <button
              key={v.value}
              className={visibility === v.value ? 'radio on' : 'radio'}
              style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', textAlign: 'left' }}
              onClick={() => setVisibility(v.value)}
            >
              <span>
                <div className="radio-label">{v.label}</div>
                <div className="ex-meta">{v.desc}</div>
              </span>
              <span style={{ color: 'var(--sub)', display: 'flex' }}>{ICONS[v.value]}</span>
            </button>
          ))}
        </div>

        <div className="label">소통 설정</div>
        <div className="option-box">
          <Toggle label="방명록 허용" on={options.allowGuestbook} onChange={(v) => setOption('allowGuestbook', v)} />
          <Toggle label="좋아요 수 표시" on={options.showLikes} onChange={(v) => setOption('showLikes', v)} />
          <Toggle label="작품 댓글 허용" on={options.allowComments} onChange={(v) => setOption('allowComments', v)} />
          <Toggle label="작품 저장·공유 허용" on={options.allowSave} onChange={(v) => setOption('allowSave', v)} />
          <Toggle label="전시 기간 종료 시 자동 비공개" on={options.autoPrivate} onChange={(v) => setOption('autoPrivate', v)} />
        </div>

        <div className="label">발행 전 확인</div>
        <div className="check-box">
          {!check && <div>확인 중…</div>}
          {check && check.ready && (
            <div>✓ 기본 정보 · 전시관 꾸미기 · 작품 {check.artwork_count}점 등록 완료</div>
          )}
          {check && !check.ready &&
            check.checks.map((c) => (
              <div key={c.key} style={c.done ? undefined : { color: '#bf4740' }}>
                {c.done ? '✓' : '✗'} {c.label}{c.done ? ' 완료' : ' 필요'}
              </div>
            ))}
        </div>

        {error && <div className="field-err">{error}</div>}
      </div>

      <div className="bottom-bar" style={{ flexDirection: 'column', gap: 8 }}>
        <div style={{ display: 'flex', gap: 8 }}>
          <button type="button" className="btn secondary btn-prev" onClick={() => navigate(-1)} disabled={busy}>이전</button>
          <Button onClick={handlePublish} disabled={busy}>전시회 발행하기</Button>
        </div>
        <button className="text-link" onClick={goReserve}>또는 오픈 예약하기 ›</button>
      </div>
    </div>
  )
}

export default PublishSettings
