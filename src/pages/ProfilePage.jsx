import { useEffect, useState } from 'react'
import { useNavigate, useParams } from 'react-router-dom'
import Icon from '../components/Icon'
import { getMe, getProfile, getAuthorExhibitions, follow, unfollow, mediaUrl } from '../api'

// 13 작가 프로필 / 이웃 (/profile = 내 프로필, /profile/:userId = 다른 작가)
function ProfilePage() {
  const navigate = useNavigate()
  const { userId } = useParams()
  const [tab, setTab] = useState('전시회')
  const [p, setP] = useState(null)
  const [exhibitions, setExhibitions] = useState([])
  const [error, setError] = useState('')

  useEffect(() => {
    const load = userId ? getProfile(userId) : getMe().then((m) => ({ ...m, is_me: true, is_following: false }))
    load
      .then((u) => {
        setP(u)
        getAuthorExhibitions(u.id, null, 50).then((r) => setExhibitions(r.items)).catch(() => {})
      })
      .catch((err) => setError(err.message || '프로필을 불러오지 못했어요.'))
  }, [userId])

  const toggleFollow = async () => {
    try {
      const r = p.is_following ? await unfollow(p.id) : await follow(p.id)
      setP((u) => ({ ...u, is_following: r.is_following, follower_count: r.follower_count }))
    } catch (err) {
      setError(err.message || '잠시 후 다시 시도해 주세요.')
    }
  }

  // 이 사람의 이웃 목록 (내 프로필이면 내 이웃 화면)
  const neighbors = (t) => (p.is_me ? `/neighbors?tab=${t}` : `/neighbors?user=${p.id}&tab=${t}`)

  if (!p) {
    return (
      <div className="pf">
        <div className="pf-cover">
          <button onClick={() => navigate(-1)} aria-label="뒤로"><Icon name="back" size={24} /></button>
        </div>
        <p className="empty">{error || '불러오는 중…'}</p>
      </div>
    )
  }

  return (
    <div className="pf">
      <div className="pf-cover">
        <button onClick={() => navigate(-1)} aria-label="뒤로"><Icon name="back" size={24} /></button>
        <div
          className="pf-avatar"
          style={p.profile_image_url ? { background: `url(${mediaUrl(p.profile_image_url)}) center / cover` } : undefined}
        />
      </div>
      <div className="pf-body">
        <div className="pf-name">{p.nickname}</div>
        <div className="pf-bio">{p.bio}</div>

        <div className="pf-stats">
          <div><b>{(p.exhibition_count ?? exhibitions.length).toLocaleString()}</b><span>전시회</span></div>
          <div onClick={() => navigate(neighbors('followers'))}><b>{p.follower_count.toLocaleString()}</b><span>{p.is_me ? '나를 추가한 이웃' : `${p.nickname}님을 추가한 이웃`}</span></div>
          <div onClick={() => navigate(neighbors('mine'))}><b>{p.following_count.toLocaleString()}</b><span>이웃</span></div>
        </div>

        <div className="pf-actions">
          {p.is_me ? (
            <button className="btn secondary" onClick={() => navigate('/profile/edit')}>프로필 수정</button>
          ) : (
            <button className={p.is_following ? 'btn secondary' : 'btn primary'} onClick={toggleFollow}>
              {p.is_following ? '✓ 이웃 중' : '이웃 추가'}
            </button>
          )}
        </div>
        {error && <div className="field-err">{error}</div>}

        <div className="pf-tabs">
          {['전시회', '소개'].map((t) => (
            <button key={t} className={tab === t ? 'on' : ''} onClick={() => setTab(t)}>{t}</button>
          ))}
        </div>

        {tab === '전시회' ? (
          <div className="pf-grid">
            {exhibitions.length === 0 && <p className="empty">아직 공개한 전시가 없어요.</p>}
            {exhibitions.map((ex) => (
              <div key={ex.id} onClick={() => navigate(`/exhibitions/${ex.id}`)}>
                <div
                  className="pf-thumb"
                  style={{ background: ex.cover_image_url ? `url(${mediaUrl(ex.cover_image_url)}) center / cover` : 'linear-gradient(180deg, #e8ddd0, #c2aa92)' }}
                />
                <b>{ex.title || '제목 없는 전시'}</b>
                {ex.like_count != null && <span><Icon name="heart" size={14} /> {ex.like_count.toLocaleString()}</span>}
              </div>
            ))}
          </div>
        ) : (
          <p className="empty">{p.bio || '아직 소개가 없어요.'}</p>
        )}
      </div>
    </div>
  )
}

export default ProfilePage
