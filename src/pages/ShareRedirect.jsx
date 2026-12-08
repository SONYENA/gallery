import { useEffect, useState } from 'react'
import { useNavigate, useParams } from 'react-router-dom'
import { getExhibitionBySlug } from '../api'

// 공유 링크(/e/주소)로 들어오면 해당 전시 소개 화면으로 보내줘요
function ShareRedirect() {
  const { slug } = useParams()
  const navigate = useNavigate()
  const [error, setError] = useState('')

  useEffect(() => {
    getExhibitionBySlug(slug)
      .then((ex) => navigate(ex.status === 'scheduled' && !ex.is_owner ? `/exhibitions/${ex.id}/upcoming` : `/exhibitions/${ex.id}/intro`, { replace: true }))
      .catch((err) => setError(err.message || '전시회를 찾을 수 없어요.'))
  }, [slug, navigate])

  return <p className="empty" style={{ padding: 40, textAlign: 'center' }}>{error || '전시회를 여는 중…'}</p>
}

export default ShareRedirect
