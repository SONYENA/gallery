import { useNavigate } from 'react-router-dom'
import { exhibitions, artworks } from '../mocks/data'

function Preview() {
  const navigate = useNavigate()
  const ex = exhibitions[0]
  const works = artworks.filter((a) => a.exhibitionId === ex.id)

  return (
    <div className="preview">
      <div className="preview-top">
        <span>미리보기 · 보는 사람에게 보이는 화면</span>
        <button onClick={() => navigate(-1)}>✕</button>
      </div>

      <div className="hero" style={{ background: ex.cover, margin: 0, borderRadius: 0 }}>
        <span className="hero-tag">여행</span>
        <h1 className="hero-title">{ex.title}</h1>
        <div className="hero-date">{ex.startDate} ~ {ex.endDate}</div>
      </div>

      <div className="preview-wall">
        {works.map((w) => (
          <div key={w.id} className="preview-frame">
            <div style={{ background: w.image, height: 150 }} />
            <div className="ex-meta" style={{ marginTop: 6 }}>{w.title}</div>
          </div>
        ))}
      </div>

      <div className="preview-actions">
        <button className="btn secondary" onClick={() => navigate('/compose')}>편집으로</button>
        <button className="btn primary" onClick={() => navigate('/publish')}>공개 설정</button>
      </div>
    </div>
  )
}

export default Preview
