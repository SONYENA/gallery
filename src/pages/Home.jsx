import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import Icon from '../components/Icon'
import { getHome, listExhibitions, mediaUrl } from '../api'
import { ddayOf } from '../lib/kst'

const TABS = ['홈', '카테고리', '인기', '최신']
const FALLBACK = 'linear-gradient(180deg, #e8ddd0, #c2aa92)'
const cover = (u, dim) => (u ? `${dim ? 'linear-gradient(rgba(0,0,0,.15), rgba(0,0,0,.45)), ' : ''}url(${mediaUrl(u)}) center / cover` : FALLBACK)

// 04 홈 / 공개 전시 탐색
function Home() {
  const navigate = useNavigate()
  const [tab, setTab] = useState('홈')
  const [featured, setFeatured] = useState(null)
  const [list, setList] = useState([])
  const [upcoming, setUpcoming] = useState([])
  const [error, setError] = useState('')

  const handleTab = (t) => {
    if (t === '카테고리') {
      navigate('/categories')
      return
    }
    setTab(t)
  }

  useEffect(() => {
    setError('')
    if (tab === '홈') {
      getHome()
        .then((r) => { setFeatured(r.featured); setList(r.popular); setUpcoming(r.upcoming || []) })
        .catch((err) => setError(err.message || '전시를 불러오지 못했어요.'))
    } else {
      listExhibitions({ sort: tab === '최신' ? 'latest' : 'popular' })
        .then((r) => { setFeatured(null); setList(r.items); setUpcoming([]) })
        .catch((err) => setError(err.message || '전시를 불러오지 못했어요.'))
    }
  }, [tab])

  const open = (id) => navigate(`/exhibitions/${id}/intro`)

  // 오픈 예정 카드: "민준 · 12월 11일 오후 6시 오픈 · 3명 대기 중"
  const openAt = (iso) => {
    const k = new Date(new Date(iso).getTime() + 9 * 3600000) // 한국 시간
    const h = k.getUTCHours(), m = k.getUTCMinutes()
    return `${k.getUTCMonth() + 1}월 ${k.getUTCDate()}일 ${h < 12 ? '오전' : '오후'} ${h % 12 || 12}시${m ? ` ${m}분` : ''}`
  }

  return (
    <div>
      <div className="home-header">
        <div className="logo">Gallery</div>
        <button className="icon-plain" aria-label="알림" onClick={() => navigate('/alerts')}>
          <Icon name="bell" />
        </button>
      </div>

      <div className="home-tabs">
        {TABS.map((t) => (
          <button key={t} className={tab === t ? 'chip active' : 'chip'} onClick={() => handleTab(t)}>
            {t}
          </button>
        ))}
      </div>

      <div className="home-content">
        {featured && (
          <button className="hero-banner" style={{ background: cover(featured.cover_image_url, true) }} onClick={() => open(featured.id)}>
            <span className="hero-banner-sub">이번 주의 추천 전시</span>
            <span className="hero-banner-title">{featured.title || '제목 없는 전시'}</span>
          </button>
        )}

        <h2 className="section-title">{tab === '최신' ? '최근 열린 전시회' : '지금 인기 있는 전시회'}</h2>
        {error && <div className="field-err">{error}</div>}
        {!error && !featured && list.length === 0 && <p className="empty">아직 공개된 전시가 없어요.</p>}
        <div className="popular-grid">
          {list.map((ex) => (
            <button key={ex.id} className="pop-card" onClick={() => open(ex.id)}>
              <div className="pop-cover" style={{ background: cover(ex.cover_image_url) }} />
              <div className="pop-title">{ex.title || '제목 없는 전시'}</div>
              <div className="pop-meta">
                {ex.owner.nickname}
                {ex.like_count != null && (
                  <>
                    <Icon name="heart" size={14} />
                    {ex.like_count.toLocaleString()}
                  </>
                )}
              </div>
            </button>
          ))}
        </div>

        {upcoming.length > 0 && (
          <>
            <h2 className="section-title">오픈 예정 전시회</h2>
            <div className="upc-list">
              {upcoming.map((u) => {
                const d = ddayOf(u.opens_at)
                return (
                  <button key={u.id} className="upc-card" onClick={() => navigate(`/exhibitions/${u.id}/upcoming`)}>
                    <div className="upc-cover" style={{ background: cover(u.cover_image_url) }} />
                    <div className="upc-text">
                      <b>{u.title || '제목 없는 전시'}</b>
                      <span>{u.owner.nickname} · {openAt(u.opens_at)} 오픈</span>
                      {u.waiting_count > 0 && <span>이웃 {u.waiting_count.toLocaleString()}명 대기 중</span>}
                    </div>
                    <em className="upc-dday">{d === 0 ? 'D-DAY' : `D-${d}`}</em>
                  </button>
                )
              })}
            </div>
          </>
        )}
      </div>
    </div>
  )
}

export default Home
