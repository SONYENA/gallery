import { useEffect, useState } from 'react'
import { useNavigate, useParams } from 'react-router-dom'
import NavBar from '../components/NavBar'
import { getExhibition, listArtworks, mediaUrl } from '../api'

const TABS = ['전시 소개', '작품 목록', '장소 정보']
const dot = (d) => (d ? d.replace(/-/g, '.') : '')

// 11 전시 정보 (전시 소개 / 작품 목록 / 장소 정보)
function ExhibitionInfo() {
  const { id } = useParams()
  const navigate = useNavigate()
  const [ex, setEx] = useState(null)
  const [works, setWorks] = useState([])
  const [tab, setTab] = useState('전시 소개')

  useEffect(() => {
    getExhibition(id).then(setEx).catch(() => {})
    listArtworks(id).then((r) => setWorks(r.items)).catch(() => {})
  }, [id])

  if (!ex) return <div className="app no-tab"><NavBar title="전시 정보" /><p className="empty">불러오는 중…</p></div>
  const place = ex.place

  return (
    <div className="app no-tab">
      <NavBar title="전시 정보" />
      <div className="info-tabs">
        {TABS.map((t) => (
          <button key={t} className={tab === t ? 'on' : ''} onClick={() => setTab(t)}>{t}</button>
        ))}
      </div>
      <div className="info-body">
        {tab === '전시 소개' && (
          <>
            <h2 className="info-h">{ex.title || '제목 없는 전시'}</h2>
            <div className="info-sub">{ex.start_date ? `${dot(ex.start_date)} ~ ${dot(ex.end_date)}` : '기간 미정'}</div>
            <p className="info-text">{ex.description}</p>
          </>
        )}
        {tab === '작품 목록' && (
          <div className="info-works">
            {works.map((w) => (
              <button key={w.id} onClick={() => navigate(`/artworks/${w.id}/view`)}>
                <div style={{ background: `#f1ebe3 url(${mediaUrl(w.image.url)}) center / cover` }} />
                <b>{w.title || '무제'}</b>
                <span>{[w.year, w.medium].filter(Boolean).join(' · ')}</span>
              </button>
            ))}
          </div>
        )}
        {tab === '장소 정보' && (
          <>
            <h2 className="info-h">전시 장소</h2>
            {place ? (
              <>
                <div className="info-place">
                  <div><b>{place.name}</b><span>{place.road_address || place.address}</span></div>
                </div>
                <div className="info-map">📍</div>
                <div className="up-fill" />
                <a
                  className="btn secondary info-link"
                  href={place.map_url || `https://map.kakao.com/link/search/${encodeURIComponent(place.name)}`}
                  target="_blank" rel="noreferrer"
                >
                  카카오맵에서 보기
                </a>
              </>
            ) : (
              <p className="empty">등록된 장소가 없어요.</p>
            )}
          </>
        )}
      </div>
    </div>
  )
}

export default ExhibitionInfo
