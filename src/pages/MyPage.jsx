import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import ExhibitionCard from '../components/ExhibitionCard'
import { getMe, getMyExhibitions, getFollowing, logout, mediaUrl } from '../api'

const TABS = [
  { label: '전체', status: '' },
  { label: '공개', status: 'published' },
  { label: '임시저장', status: 'draft' },
]
const COLORS = ['#d9b894', '#c9a6a0', '#a6bfb0', '#a9a6cc', '#99b0c7', '#9eb285']

// 서버 응답을 카드가 쓰는 모양으로 바꿔요
const toCard = (ex) => ({
  id: ex.id,
  status: ex.status === 'published' ? '공개' : '임시저장',
  title: ex.title || '제목 없는 전시',
  cover: ex.cover_image_url ? `url(${mediaUrl(ex.cover_image_url)}) center / cover` : 'linear-gradient(180deg, #e8ddd0, #c2aa92)',
  startDate: ex.start_date,
  endDate: ex.end_date,
  artworkCount: ex.artwork_count ?? null,
  likeCount: ex.like_count,
})

// C1 마이페이지 · 내 전시회 목록
function MyPage() {
  const [me, setMe] = useState(null)
  const [filter, setFilter] = useState('')
  const [items, setItems] = useState([])
  const [counts, setCounts] = useState({ all: 0, published: 0, draft: 0 })
  const [neighbors, setNeighbors] = useState({ total: 0, items: [] })
  const navigate = useNavigate()
  const goNew = () => navigate('/exhibitions/new', { state: { fresh: true } })

  useEffect(() => {
    getMe()
      .then((m) => {
        setMe(m)
        getFollowing(m.id, 5).then(setNeighbors).catch(() => {})
      })
      .catch(() => {})
  }, [])
  useEffect(() => {
    getMyExhibitions(filter).then((r) => { setItems(r.items); setCounts(r.counts) }).catch(() => {})
  }, [filter])

  const doLogout = async () => {
    if (!window.confirm('로그아웃할까요?')) return
    await logout().catch(() => {})
    navigate('/login', { replace: true })
  }

  const count = (t) => (t.status === '' ? counts.all : counts[t.status])
  const more = Math.max(0, neighbors.total - neighbors.items.length)

  return (
    <div>
      <div className="page-title">마이페이지</div>

      <div className="profile">
        <div
          className="avatar"
          style={me && me.profile_image_url ? { background: `url(${mediaUrl(me.profile_image_url)}) center / cover` } : undefined}
          onClick={() => navigate('/profile')}
        />
        <div>
          <div className="profile-name">{me ? me.nickname : ''}</div>
          <div className="profile-stats">
            전시회 {me ? me.exhibition_count ?? counts.all : counts.all} · 작품 {me ? me.artwork_count ?? 0 : 0}
          </div>
        </div>
      </div>

      <div className="section-head">
        <h2>이웃 목록 <span className="ex-meta">{neighbors.total}</span></h2>
        <button className="text-link" onClick={() => navigate('/neighbors')}>전체보기</button>
      </div>
      <div style={{ display: 'flex', gap: 14, padding: '0 20px 18px', alignItems: 'center' }}>
        {neighbors.items.map((u, i) => (
          <div key={u.id} style={{ textAlign: 'center', width: 46 }} onClick={() => navigate(`/profile/${u.id}`)}>
            <div
              style={{
                width: 44, height: 44, borderRadius: '50%', margin: '0 auto 4px', color: '#fff', fontWeight: 700,
                display: 'flex', alignItems: 'center', justifyContent: 'center',
                background: u.profile_image_url ? `url(${mediaUrl(u.profile_image_url)}) center / cover` : COLORS[i % COLORS.length],
              }}
            >
              {u.profile_image_url ? '' : u.nickname[0].toUpperCase()}
            </div>
            <div className="ex-meta" style={{ overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>{u.nickname}</div>
          </div>
        ))}
        {more > 0 && (
          <button className="ex-meta" onClick={() => navigate('/neighbors')} style={{ width: 46, textAlign: 'center' }}>+{more}<br />더보기</button>
        )}
        {neighbors.total === 0 && <p className="empty" style={{ margin: 0 }}>아직 이웃이 없어요</p>}
      </div>

      <div className="section-head">
        <h2>내 전시회</h2>
        <button className="btn-small" onClick={goNew}>+ 새 전시회</button>
      </div>

      <div className="filter-tabs">
        {TABS.map((t) => (
          <button key={t.label} className={filter === t.status ? 'chip active' : 'chip'} onClick={() => setFilter(t.status)}>
            {t.label} {count(t)}
          </button>
        ))}
      </div>

      <div className="card-list">
        {items.map((ex) => (
          <ExhibitionCard key={ex.id} exhibition={toCard(ex)} onClick={() => navigate(`/exhibitions/${ex.id}${ex.status === 'published' ? '' : '/manage'}`)} />
        ))}
      </div>

      <button className="add-dashed" onClick={goNew}>+ 새 전시회 만들기</button>

      <div style={{ textAlign: 'center', padding: '8px 0 24px' }}>
        <button className="text-link" onClick={doLogout}>로그아웃</button>
      </div>
    </div>
  )
}

export default MyPage
