import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import NavBar from '../components/NavBar'
import Button from '../components/Button'
import Icon from '../components/Icon'
import { login } from '../api'

function Login() {
  const navigate = useNavigate()
  const [id, setId] = useState('')
  const [pw, setPw] = useState('')
  const [show, setShow] = useState(false)
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)

   const handleLogin = async (e) => {
    e.preventDefault()
    setError('')
    setLoading(true)
    try {
      await login(id.trim(), pw)
      navigate('/home')
    } catch (err) {
      setError(err.message || '로그인에 실패했어요.')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="app no-tab">
      <NavBar />
      <form className="auth-body" onSubmit={handleLogin}>
        <h1 className="auth-title">로그인</h1>
        <p className="auth-sub">다시 만나서 반가워요.</p>
        <div className="auth-gap" />

        <div className="field">
          <label>아이디 또는 이메일</label>
          <div className="field-input">
            <input
              placeholder="아이디 또는 이메일을 입력해 주세요"
              value={id}
              onChange={(e) => setId(e.target.value)}
              autoComplete="username"
            />
          </div>
        </div>

        <div className="field">
          <label>비밀번호</label>
          <div className="field-input">
            <input
              type={show ? 'text' : 'password'}
              placeholder="비밀번호를 입력해 주세요"
              value={pw}
              onChange={(e) => setPw(e.target.value)}
              autoComplete="current-password"
            />
            <button
              type="button"
              className="eye"
              onClick={() => setShow(!show)}
              aria-label="비밀번호 보기"
            >
              <Icon name={show ? 'eyeOff' : 'eye'} size={20} />
            </button>
          </div>
        </div>

        {error && <div className="field-err">{error}</div>}
        <div className="auth-gap" />
        <Button disabled={!id.trim() || !pw || loading}>로그인</Button>
        <button type="button" className="auth-link" onClick={() => navigate('/signup')}>
          아직 계정이 없나요? 회원가입
        </button>
      </form>
    </div>
  )
}

export default Login
