import { useEffect, useState } from 'react'
import { useNavigate, useParams } from 'react-router-dom'
import Header from '../components/Header'
import Button from '../components/Button'
import Modal from '../components/Modal'
import { getExhibition, listArtworks, deleteExhibition, mediaUrl, CATEGORY } from '../api'

const FALLBACK = 'linear-gradient(180deg, #e8ddd0, #c2aa92)'
const dot = (d) => (d ? d.replace(/-/g, '.') : '')
const S = { fill: 'none', stroke: 'currentColor', strokeWidth: 1.6, strokeLinecap: 'round', strokeLinejoin: 'round' }
const IC = {
  info: <svg width="20" height="20" viewBox="0 0 24 24" {...S}><rect x="4" y="3" width="16" height="18" rx="2" /><path d="M8 8h8M8 12h8M8 16h5" /></svg>,
  pen: <svg width="20" height="20" viewBox="0 0 24 24" {...S}><path d="M4 20h4L19 9l-4-4L4 16v4z" /></svg>,
  image: <svg width="20" height="20" viewBox="0 0 24 24" {...S}><rect x="3" y="4" width="18" height="16" rx="2" /><circle cx="9" cy="10" r="1.6" /><path d="M4 18l5-5 4 4 3-3 4 4" /></svg>,
  globe: <svg width="20" height="20" viewBox="0 0 24 24" {...S}><circle cx="12" cy="12" r="9" /><path d="M3 12h18M12 3c3 3 3 15 0 18M12 3c-3 3-3 15 0 18" /></svg>,
}

// C5 전시회 관리 (작가용)
function ExhibitionManage() {
  const { id } = useParams()
  const navigate = useNavigate()
  const [ex, setEx] = useState(null)
  const [works, setWorks] = useState([])
  const [error, setError] = useState('')
  const [showAll, setShowAll] = useState(false) // 6점 넘으면 "전체 보기"로 펼쳐요
  const [askDelete, setAskDelete] = useState(false)

  useEffect(() => {
    // 꾸미기·작품 추가·공개 설정이 이 전시를 고치도록 "편집 중인 전시"로 정해 둬요
    try { sessionStorage.setItem('exId', String(id)) } catch { /* 무시 */ }
    getExhibition(id).then(setEx).catch((err) => setError(err.message || '전시회를 찾을 수 없어요.'))
    listArtworks(id).then((r) => setWorks(r.items)).catch(() => {})
  }, [id])

  const remove = async () => {
    try {
      await deleteExhibition(id)
      try { sessionStorage.removeItem('exId') } catch { /* 무시 */ }
      navigate('/')
    } catch (err) {
      setAskDelete(false)
      setError(err.message || '삭제하지 못했어요.')
    }
  }

  if (!ex) return <p className="empty">{error || '불러오는 중…'}</p>

  const cover = ex.cover_image_url ? `url(${mediaUrl(ex.cover_image_url)}) center / cover` : FALLBACK
  const published = ex.status === 'published'
  const meta = [ex.start_date ? `${dot(ex.start_date)} ~ ${dot(ex.end_date)}` : '기간 미정', CATEGORY[ex.category]].filter(Boolean).join(' · ')
  const shown = showAll ? works : works.slice(0, 6)

  return (
    <div>
      <Header title="전시회 관리" />
      <div className="hero short" style={{ background: cover }}>
        <span className="hero-tag">{published ? '공개 중' : '임시저장'}</span>
      </div>
      <div className="pad">
        <h2 className="manage-title">{ex.title || '제목 없는 전시'}</h2>
        <div className="ex-meta">{meta}</div>

        <div className="stat-row">
          <div><b>{(ex.stats.like_count ?? 0).toLocaleString()}</b><span>좋아요</span></div>
          <div><b>{ex.stats.guestbook_count.toLocaleString()}</b><span>방명록</span></div>
          <div><b>{ex.stats.view_count.toLocaleString()}</b><span>조회</span></div>
        </div>

        <div className="manage-btns">
          <button onClick={() => navigate(`/exhibitions/${ex.id}/edit`, { state: { load: true } })}>{IC.info}<span>기본 정보</span></button>
          <button onClick={() => navigate('/decorate')}>{IC.pen}<span>전시관 꾸미기</span></button>
          <button onClick={() => navigate(`/exhibitions/${ex.id}/artworks`)}>{IC.image}<span>작품 관리</span></button>
          <button onClick={() => navigate('/publish')}>{IC.globe}<span>공개 설정</span></button>
        </div>

        <div className="section-head" style={{ padding: '18px 0 10px' }}>
          <h2>작품 {works.length}점</h2>
          {works.length > 6 && (
            <button className="ex-meta" onClick={() => setShowAll(!showAll)}>{showAll ? '접기' : '전체 보기'}</button>
          )}
        </div>
        <div className="grid3">
          {shown.map((w) => (
            <div key={w.id} className="grid-thumb" style={{ background: `url(${mediaUrl(w.image.url)}) center / cover` }} />
          ))}
        </div>

        <button className="add-dashed" style={{ marginTop: 14 }} onClick={() => navigate('/artworks/new')}>
          ＋ 작품 추가
        </button>

        {error && <div className="field-err">{error}</div>}
        <button className="text-link" style={{ marginTop: 24, display: 'block', width: '100%' }} onClick={() => setAskDelete(true)}>
          전시회 삭제
        </button>
      </div>

      {askDelete && (
        <Modal title="전시회를 삭제할까요?" desc="삭제하면 작품과 방명록도 함께 사라지고 되돌릴 수 없어요.">
          <Button onClick={remove}>삭제하기</Button>
          <button className="text-link" onClick={() => setAskDelete(false)}>취소</button>
        </Modal>
      )}
    </div>
  )
}

export default ExhibitionManage
