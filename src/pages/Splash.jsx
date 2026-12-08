import { useNavigate } from 'react-router-dom'

// 01 온보딩 / 스플래시
function Splash() {
  const navigate = useNavigate()
  return (
    <div className="splash">
      <div className="splash-frame">
        <div style={{ background: 'linear-gradient(180deg,#bfd3e4,#5f87ab 50%,#27425c)' }} />
      </div>
      <div className="splash-kicker">온라인 전시 플랫폼</div>
      <div className="splash-logo">Gallery</div>
      <p className="splash-desc">
        일상의 순간이 전시가 되는 공간,<br />당신만의 갤러리를 만들어보세요.
      </p>
      <div className="splash-fill" />
      <div className="splash-dots"><i className="on" /><i /><i /><i /></div>
      <button className="btn primary splash-btn" onClick={() => navigate('/login')}>시작하기</button>
    </div>
  )
}

export default Splash
