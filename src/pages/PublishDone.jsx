import { useEffect, useState } from 'react'
import { useNavigate, useLocation } from 'react-router-dom'
import Button from '../components/Button'
import { getExhibition, mediaUrl } from '../api'
import { openLabel } from '../lib/kst'

// D7 발행 완료 — 방금 발행한 내 전시의 제목·표지·공유 링크를 보여줘요
function PublishDone() {
  const navigate = useNavigate()
  const id = (useLocation().state || {}).id
  const [ex, setEx] = useState(null)
  const [copied, setCopied] = useState(false)
  const scheduled = Boolean(ex && ex.status === 'scheduled' && ex.opening)

  useEffect(() => {
    if (id) getExhibition(id).then(setEx).catch(() => {})
  }, [id])

  // 공유 링크: 발행하면 서버가 share_slug를 만들어 줘요
  const link = ex && ex.share_slug ? `${window.location.origin}/e/${ex.share_slug}` : ''
  const shown = link.replace(/^https?:\/\//, '')

  const copyLink = async () => {
    if (!link) return
    try {
      await navigator.clipboard.writeText(link)
      setCopied(true)
      setTimeout(() => setCopied(false), 2000)
    } catch { /* 복사 권한이 없으면 무시 */ }
  }

  const cover = ex && ex.cover_image_url ? `url(${mediaUrl(ex.cover_image_url)}) center / cover` : 'linear-gradient(180deg, #8fa3c4, #2e4468)'

  return (
    <div className="done" style={{ position: 'relative' }}>
      <button className="header-back" style={{ position: 'absolute', top: 8, left: 12 }} onClick={() => navigate('/')} aria-label="뒤로">‹</button>
      <div className="done-check">✓</div>
      {scheduled ? (
        <>
          <h1 className="done-title">오픈이 예약됐어요!</h1>
          <p className="ex-meta">{openLabel(ex.opening.opens_at)}에 자동으로 열려요.</p>
        </>
      ) : (
        <>
          <h1 className="done-title">전시회가 열렸어요!</h1>
          <p className="ex-meta">이제 누구나 전시를 관람하고 방명록을 남길 수 있어요.</p>
        </>
      )}

      <div className="done-card">
        <div className="done-thumb" style={{ background: cover }} />
        <div className="done-name">{ex ? ex.title || '제목 없는 전시' : ' '}</div>
        <div className="done-link" onClick={copyLink}>
          {shown || (id ? '링크를 만드는 중…' : '내 전시회 목록에서 확인해요')} {copied ? '✓ 복사됨' : '📋'}
        </div>
      </div>

      <div className="done-buttons">
        <Button onClick={() => navigate(id ? `/exhibitions/${id}` : '/')}>전시 보러가기</Button>
        <Button variant="secondary" onClick={copyLink} disabled={!link}>
          {copied ? '링크가 복사됐어요!' : '링크 공유하기'}
        </Button>
        <button className="text-link" onClick={() => navigate('/')}>
          내 전시회 목록으로
        </button>
      </div>
    </div>
  )
}

export default PublishDone
