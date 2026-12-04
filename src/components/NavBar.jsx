import { useNavigate } from 'react-router-dom'
import Icon from './Icon'

function NavBar({ title }) {
  const navigate = useNavigate()

  return (
    <div className="navbar">
      <button
        className="navbar-btn"
        onClick={() => navigate(-1)}
        aria-label="뒤로"
      >
        <Icon name="back" size={22} />
      </button>
      <div className="navbar-title">{title}</div>
      <div className="navbar-btn" />
    </div>
  )
}

export default NavBar
