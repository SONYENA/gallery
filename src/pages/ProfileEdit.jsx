import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import NavBar from '../components/NavBar'
import Button from '../components/Button'
import { getMe, updateMe, uploadImage, mediaUrl } from '../api'

// 14 프로필 수정
function ProfileEdit() {
  const navigate = useNavigate()
  const [form, setForm] = useState({ nickname: '', bio: '' })
  const [imageId, setImageId] = useState(null)
  const [preview, setPreview] = useState('')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  useEffect(() => {
    getMe()
      .then((m) => {
        setForm({ nickname: m.nickname, bio: m.bio || '' })
        if (m.profile_image_url) setPreview(mediaUrl(m.profile_image_url))
      })
      .catch((err) => setError(err.message || '불러오지 못했어요.'))
  }, [])

  const pick = async (e) => {
    const file = e.target.files && e.target.files[0]
    if (!file) return
    setError('')
    setPreview(URL.createObjectURL(file))
    try {
      const img = await uploadImage(file)
      setImageId(img.id)
    } catch (err) {
      setError(err.message || '이미지를 올리지 못했어요.')
    }
  }

  const handleSave = async () => {
    setError('')
    setBusy(true)
    try {
      const data = { nickname: form.nickname.trim(), bio: form.bio.trim() || null }
      if (imageId) data.profile_image_id = imageId
      await updateMe(data)
      navigate(-1)
    } catch (err) {
      setError(err.message || '저장하지 못했어요.')
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="app no-tab">
      <NavBar title="프로필 수정" />
      <div className="pe-body">
        <label className="pe-avatar-wrap">
          <div
            className="pe-avatar"
            style={preview ? { background: `url(${preview}) center / cover` } : undefined}
          />
          <span className="pe-camera" aria-hidden>
            <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="#fff" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><path d="M4 8h3l2-3h6l2 3h3v11H4z" /><circle cx="12" cy="13" r="3.500" /></svg>
          </span>
          <input type="file" accept="image/*" onChange={pick} style={{ display: 'none' }} />
        </label>
        <label className="pe-label">닉네임 *</label>
        <input className="pe-input" value={form.nickname} onChange={(e) => setForm({ ...form, nickname: e.target.value })} />
        <label className="pe-label">한 줄 소개</label>
        <textarea className="pe-input pe-area" value={form.bio} onChange={(e) => setForm({ ...form, bio: e.target.value })} />
        {error && <div className="field-err">{error}</div>}
        <div className="up-fill" />
        <Button onClick={handleSave} disabled={form.nickname.trim() === '' || busy}>저장하기</Button>
      </div>
    </div>
  )
}

export default ProfileEdit