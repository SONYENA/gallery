import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import NavBar from '../components/NavBar'
import { getMe, getFollowing, getFollowers, follow, unfollow, mediaUrl } from '../api'

const COLORS = ['#d9b894', '#99b0c7', '#9eb285', '#cc998c', '#b8a6cc', '#b29e80']

// C8 이웃 목록
function Neighbors() {
  const navigate = useNavigate()
  const [tab, setTab] = useState('mine')
  const [data, setData] = useState({ mine: { total: 0, items: [] }, followers: { total: 0, items: [] } })
  const [error, setError] = useState('')

  const load = async () => {
    try {
      const me = await getMe()
      const [a, b] = await Promise.all([getFollowing(me.id), getFollowers(me.id)])
      setData({ mine: a, followers: b })
    } catch (err) {
      setError(err.message || '이웃 목록을 불러오지 못했어요.')
    }
  }

  useEffect(() => {
    load()
  }, [])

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
      <NavBar title="이웃" />
      <div className="nb-tabs">
        <button className={tab === 'mine' ? 'on' : ''} onClick={() => setTab('mine')}>내 이웃 {data.mine.total}</button>
        <button className={tab === 'followers' ? 'on' : ''} onClick={() => setTab('followers')}>나를 추가한 이웃 {data.followers.total.toLocaleString()}</button>
      </div>
      <div className="nb-note">이웃은 한쪽만 추가해도 돼요. 내 이웃의 새 전시를 가장 먼저 볼 수 있어요.</div>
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