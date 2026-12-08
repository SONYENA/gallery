import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import NavBar from '../components/NavBar'
import Icon from '../components/Icon'
import { getCategories, listExhibitions, mediaUrl } from '../api'

const FALLBACK = 'linear-gradient(180deg, #e8ddd0, #c2aa92)'

// 05 카테고리 → 카테고리를 고르면 그 전시 목록
function Category() {
  const navigate = useNavigate()
  const [cats, setCats] = useState([])
  const [sel, setSel] = useState(null)
  const [list, setList] = useState([])

  useEffect(() => { getCategories().then((r) => setCats(r.items)).catch(() => {}) }, [])
  useEffect(() => {
    if (!sel) return
    setList([])
    listExhibitions({ category: sel.code }).then((r) => setList(r.items)).catch(() => {})
  }, [sel])

  if (sel) {
    return (
      <div>
        <div className="navbar">
          <button className="navbar-btn" onClick={() => setSel(null)} aria-label="뒤로"><Icon name="back" size={22} /></button>
          <div className="navbar-title">{sel.label}</div>
          <div className="navbar-btn" />
        </div>
        <div className="home-content">
          {list.length === 0 && <p className="empty">이 카테고리엔 아직 전시가 없어요.</p>}
          <div className="popular-grid">
            {list.map((ex) => (
              <button key={ex.id} className="pop-card" onClick={() => navigate(`/exhibitions/${ex.id}/intro`)}>
                <div className="pop-cover" style={{ background: ex.cover_image_url ? `url(${mediaUrl(ex.cover_image_url)}) center / cover` : FALLBACK }} />
                <div className="pop-title">{ex.title || '제목 없는 전시'}</div>
                <div className="pop-meta">
                  {ex.owner.nickname}
                  {ex.like_count != null && (<><Icon name="heart" size={14} />{ex.like_count.toLocaleString()}</>)}
                </div>
              </button>
            ))}
          </div>
        </div>
      </div>
    )
  }

  return (
    <div>
      <NavBar title="카테고리" />
      <div className="cat-grid">
        {cats.map((c) => (
          <button
            key={c.code}
            className="cat-card"
            style={{ background: c.cover_image_url ? `linear-gradient(rgba(0,0,0,.1), rgba(0,0,0,.4)), url(${mediaUrl(c.cover_image_url)}) center / cover` : FALLBACK }}
            onClick={() => setSel(c)}
          >
            {c.label}
          </button>
        ))}
      </div>
    </div>
  )
}

export default Category
