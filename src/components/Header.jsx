import { useNavigate } from 'react-router-dom'

function Header({ title, right, onBack }) {
  const navigate = useNavigate()

  return (
    <div className="header">
      <button className="header-back" onClick={onBack || (() => navigate(-1))}>
        ‹
      </button>
      <div className="header-title">{title}</div>
      <div className="header-right">{right}</div>
    </div>
  )
}

export default Header
