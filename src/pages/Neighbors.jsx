import { useEffect, useState } from 'react'
import { useNavigate, useSearchParams } from 'react-router-dom'
import NavBar from '../components/NavBar'
import { getMe, getProfile, getFollowing, getFollowers, follow, unfollow, mediaUrl } from '../api'

const COLORS = ['#d9b894', '#99b0c7', '#9eb285', '#cc998c', '#b8a6cc', '#b29e80']

// C8 이웃 목록
// /neighbors = 내 이웃, /neighbors?user=12&tab=followers = 다른 사람의 이웃 (프로필에서 숫자를 눌렀을 때)
function Neighbors() {
  const navigate = useNavigate()
  const [params] = useSearchParams()
  const userId = params.get('user')
  const [tab, setTab] = useState(params.get('tab') === 'followers' ? 'followers' : 'mine')
  const [data, setData] = useState({ mine: { total: 0, items: [] }, followers: { total: 0, items: [] } })
  const [owner, setOwner] = useState(null) // 목록 주인 (다른 사람이면 닉네임을 제목에 보여줘요)
  const [error, setError] = useState('')

  const load = async () => {
    try {
      const me = await getMe()
      const id = userId || me.id
      const [a, b, who] = await Promise.all([
        getFollowing(id, 100),
        getFollowers(id),
        String(id) === String(me.id) ? null : getProfile(id),
      ])
      setData({ mine: a, followers: b })
      setOwner(who)
    } catch (err) {
      setError(err.message || '이웃 목록을 불러오지 못했어요.')
    }
  }

  useEffect(() => {
    load()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [userId])

  const toggle = async (n) => {
    try {
      if (n.is_following) await unfollow(n.id)
      else await follow(n.id)
      await load()
    } catch (err) {
      setError(err.message || '이웃 처리를 하지 못했어요.')
    }
  }

  const list = data[tab].items

  return (
    <div className="app no-tab">
      <NavBar title={owner ? `${owner.nickname}님의 이웃` : '이웃'} />
      <div className="nb-tabs">
        <button className={tab === 'mine' ? 'on' : ''} onClick={() => setTab('mine')}>{owner ? '이웃' : '내 이웃'} {data.mine.total}</button>
        <button className={tab === 'followers' ? 'on' : ''} onClick={() => setTab('followers')}>{owner ? `${owner.nickname}님을 추가한 이웃` : '나를 추가한 이웃'} {data.followers.total.toLocaleString()}</button>
      </div>
      {error && <div className="field-err">{error}</div>}
      <div className="nb-list">
        {list.length === 0 && <p className="empty">아직 이웃이 없어요.</p>}
        {list.map((n) => (
          <div className="nb-row" key={n.id}>
            <div
              className="nb-avatar"
              style={{ background: n.profile_image_url ? `url(${mediaUrl(n.profile_image_url)}) center / cover` : COLORS[n.id % COLORS.length] }}
              onClick={() => navigate(`/profile/${n.id}`)}
            >
              {n.profile_image_url ? '' : (n.nickname || '?')[0].toUpperCase()}
            </div>
            <div className="nb-text" onClick={() => navigate(`/profile/${n.id}`)}>
              <b>{n.nickname}</b><span>{n.bio || ''}</span>
            </div>
            {!n.is_me && (
              <button className={n.is_following ? 'nb-btn on' : 'nb-btn add'} onClick={() => toggle(n)}>
                {n.is_following ? '✓ 이웃 중' : '이웃 추가'}
              </button>
            )}
          </div>
        ))}
      </div>
    </div>
  )
}

export default Neighbors