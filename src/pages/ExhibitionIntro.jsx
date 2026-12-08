import { useEffect, useState } from 'react'
import { useNavigate, useParams } from 'react-router-dom'
import Icon from '../components/Icon'
import { getExhibition, getProfile, follow, unfollow, mediaUrl } from '../api'
import { copyShareLink } from '../lib/share'

const dot = (d) => (d ? d.replace(/-/g, '.') : '')

// 09 전시회 상세 (소개) — 홈에서 전시를 누르면 처음 보이는 화면
function ExhibitionIntro() {
  const { id } = useParams()
  const navigate = useNavigate()
  const [ex, setEx] = useState(null)
  const [owner, setOwner] = useState(null)
  const [error, setError] = useState('')
  const [toast, setToast] = useState('')

  const share = async () => {
    setToast((await copyShareLink(ex)) ? '링크가 복사됐어요!' : '링크를 복사하지 못했어요.')
    setTimeout(() => setToast(''), 2000)
  }

  useEffect(() => {
    getExhibition(id)
      .then((e) => {
        // 아직 열리지 않은 전시는 오픈 예고 화면으로 (작가 본인은 그대로)
        if (e.status === 'scheduled' && !e.is_owner) { navigate(`/exhibitions/${id}/upcoming`, { replace: true }); return }
        setEx(e)
        getProfile(e.owner.id).then(setOwner).catch(() => {})
      })
      .catch((err) => setError(err.message || '전시회를 찾을 수 없어요.'))
  }, [id, navigate])

  const toggleFollow = async () => {
    try {
      const r = owner.is_following ? await unfollow(owner.id) : await follow(owner.id)
      setOwner((o) => ({ ...o, is_following: r.is_following, follower_count: r.follower_count }))
    } catch { /* 무시 */ }
  }

  if (!ex) {
    return (
      <div className="app no-tab intro-page">
        <div className="intro-cover" style={{ background: 'linear-gradient(180deg, #e8ddd0, #c2aa92)' }}>
          <button onClick={() => navigate(-1)} aria-label="뒤로"><Icon name="back" size={24} /></button>
        </div>
        <p className="empty">{error || '불러오는 중…'}</p>
      </div>
    )
  }

  const cover = ex.cover_image_url ? `url(${mediaUrl(ex.cover_image_url)}) center / cover` : 'linear-gradient(180deg, #e8ddd0, #c2aa92)'

  return (
    <div className="app no-tab intro-page">
      {toast && <div className="toast">{toast}</div>}
      <div className="intro-cover" style={{ background: cover }}>
        <button onClick={() => navigate(-1)} aria-label="뒤로"><Icon name="back" size={24} /></button>
        <button aria-label="공유" onClick={share}>
          <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="#fff" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round"><path d="M12 3v12M8 7l4-4 4 4M5 13v6a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2v-6" /></svg>
        </button>
      </div>
      <div className="intro-body">
        <h1 className="intro-title">{ex.title || '제목 없는 전시'}</h1>
        <div className="intro-date">{ex.start_date ? `${dot(ex.start_date)} ~ ${dot(ex.end_date)}` : '기간 미정'}</div>
        <div className="intro-stats">
          {ex.stats.like_count != null && <span><Icon name="heart" size={14} /> {ex.stats.like_count.toLocaleString()}</span>}
          <span><Icon name="bell" size={14} /> {ex.stats.guestbook_count.toLocaleString()}</span>
          <span><Icon name="eye" size={14} /> {ex.stats.view_count.toLocaleString()}</span>
        </div>
        <div className="intro-author" onClick={() => navigate(`/profile/${ex.owner.id}`)}>
          <div
            className="avatar"
            style={owner && owner.profile_image_url ? { background: `url(${mediaUrl(owner.profile_image_url)}) center / cover` } : undefined}
          />
          <div className="intro-author-text">
            <b>{ex.owner.nickname}</b>
            <span>{owner && owner.bio ? owner.bio : ''}</span>
          </div>
          {owner && !owner.is_me && (
            <button className={owner.is_following ? 'follow on' : 'follow'} onClick={(e) => { e.stopPropagation(); toggleFollow() }}>
              {owner.is_following ? '이웃 중' : '이웃'}
            </button>
          )}
        </div>
        <p className="intro-desc">{ex.description}</p>
        <button className="intro-more" onClick={() => navigate(`/exhibitions/${ex.id}/info`)}>전시 정보 · 작품 · 장소 보기</button>
        <div className="up-fill" />
        <button className="btn primary" onClick={() => navigate(`/exhibitions/${ex.id}/enter`)}>전시 보러가기</button>
      </div>
    </div>
  )
}

export default ExhibitionIntro
