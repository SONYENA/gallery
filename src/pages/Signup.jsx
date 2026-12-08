import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import NavBar from '../components/NavBar'
import Button from '../components/Button'
import Icon from '../components/Icon'
import { signup } from '../api'

// 02 회원가입
function Signup() {
  const navigate = useNavigate()
  const [id, setId] = useState('')
  const [pw, setPw] = useState('')
  const [pw2, setPw2] = useState('')
  const [show, setShow] = useState(false)
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)

  const mismatch = pw2 !== '' && pw !== pw2
  // 서버 규칙과 같아요: 아이디 4~20자 영문·숫자·밑줄, 비밀번호 8자 이상
  const idValid = /^[A-Za-z0-9_]{4,20}$/.test(id.trim())
  const idInvalid = id.trim() !== '' && !idValid
  const pwShort = pw !== '' && pw.length < 8
  const canSubmit = idValid && pw.length >= 8 && pw === pw2 && !loading
  
  const handleSubmit = async (e) => {
    e.preventDefault()
    setError('')
    setLoading(true)
    try {
      await signup(id.trim(), pw, pw2)
      navigate('/login')
    } catch (err) {
      setError(err.message || '회원가입에 실패했어요.')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="app no-tab">
      <NavBar />
      <form className="auth-body" onSubmit={handleSubmit}>
        <h1 className="auth-title">회원가입</h1>
        <p className="auth-sub">Gallery에 오신 것을 환영해요.<br />지금, 나만의 전시를 시작해보세요.</p>
        <div className="auth-gap" />

        <div className="field">
          <label>아이디</label>
          <div className="field-input">
            <input placeholder="사용할 아이디를 입력해 주세요" value={id} onChange={(e) => setId(e.target.value)} autoComplete="username" />
          </div>
          {idInvalid && <div className="field-err">아이디는 영문·숫자·밑줄(_)로 4~20자예요.</div>}
        </div>

        <div className="field">
          <label>비밀번호</label>
          <div className="field-input">
            <input type={show ? 'text' : 'password'} placeholder="비밀번호를 입력해 주세요" value={pw} onChange={(e) => setPw(e.target.value)} autoComplete="new-password" />
            <button type="button" className="eye" onClick={() => setShow(!show)} aria-label="비밀번호 보기">
              <Icon name={show ? 'eyeOff' : 'eye'} size={20} />
            </button>
          </div>
          {pwShort && <div className="field-err">비밀번호는 8자 이상 입력해 주세요.</div>}
        </div>

        <div className="field">
          <label>비밀번호 확인</label>
          <div className="field-input">
            <input type={show ? 'text' : 'password'} placeholder="비밀번호를 다시 입력해 주세요" value={pw2} onChange={(e) => setPw2(e.target.value)} autoComplete="new-password" />
          </div>
          {mismatch && <div className="field-err">비밀번호가 서로 달라요.</div>}
        </div>

        {error && <div className="field-err">{error}</div>}
        <div className="auth-gap" />
        <Button disabled={!canSubmit}>회원가입</Button>
      </form>
    </div>
  )
}

export default Signup
