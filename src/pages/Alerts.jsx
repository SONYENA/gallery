import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { listNotifications, readNotification, readAllNotifications, mediaUrl } from '../api'

// 15 알림 — 서버 알림 목록. 방명록(전시에 남긴 글)과 댓글(작품에 남긴 글)은 따로 나뉘어요.
const CHIPS = [['', '전체'], ['exhibition', '전시'], ['comment', '댓글'], ['like', '좋아요'], ['guestbook', '방명록'], ['follow', '이웃']]
const TAG = { guestbook: '방명록', comment: '댓글' } // 말풍선 앞 작은 표시
const TINT = { exhibition: '#d9b894', like: '#a6bfb0', guestbook: '#a9a6cc', comment: '#99b0c7', follow: '#c9a6a0' }

const ago = (iso) => {
  const s = Math.max(0, Math.floor((Date.now() - new Date(iso).getTime()) / 1000))
  if (s < 60) return '방금'
  if (s < 3600) return `${Math.floor(s / 60)}분 전`
  if (s < 86400) return `${Math.floor(s / 3600)}시간 전`
  if (s < 86400 * 7) return `${Math.floor(s / 86400)}일 전`
  return new Date(iso).toLocaleDateString('ko-KR')
}

// 눌렀을 때 갈 곳
const target = (n) => {
  const ex = n.exhibition
  switch (n.type) {
    case 'guestbook': return ex ? `/exhibitions/${ex.id}/guestbook` : null
    case 'artwork_comment':
    case 'comment_reply':
    case 'artwork_like': return n.artwork ? `/artworks/${n.artwork.id}/view` : ex ? `/exhibitions/${ex.id}` : null
    case 'exhibition_opening_soon': return ex ? `/exhibitions/${ex.id}/upcoming` : null
    case 'exhibition_opened': return ex ? `/exhibitions/${ex.id}/intro` : null
    case 'exhibition_like': return ex ? `/exhibitions/${ex.id}` : null
    case 'follow': return n.actor ? `/profile/${n.actor.id}` : null
    default: return ex ? `/exhibitions/${ex.id}` : null
  }
}

// 문구 속 보낸 사람 이름만 굵게 (글자를 그대로 보여줘서 안전해요)
function Message({ text, name }) {
  const i = name ? text.indexOf(name) : -1
  if (i < 0) return <>{text}</>
  return <>{text.slice(0, i)}<b>{name}</b>{text.slice(i + name.length)}</>
}

function Alerts() {
  const navigate = useNavigate()
  const [items, setItems] = useState([])
  const [unread, setUnread] = useState(0)
  const [filter, setFilter] = useState('')
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  useEffect(() => {
    setLoading(true)
    setError('')
    listNotifications({ category: filter })
      .then((r) => { setItems(r.items); setUnread(r.unread_count) })
      .catch((err) => setError(err.message || '알림을 불러오지 못했어요.'))
      .finally(() => setLoading(false))
  }, [filter])

  const open = async (n) => {
    if (!n.is_read) {
      setItems((list) => list.map((i) => (i.id === n.id ? { ...i, is_read: true } : i)))
      setUnread((u) => Math.max(0, u - 1))
      readNotification(n.id).catch(() => {})
    }
    const to = target(n)
    if (to) navigate(to)
  }
  const readAll = async () => {
    try {
      await readAllNotifications(filter)
      setItems((list) => list.map((i) => ({ ...i, is_read: true })))
      setUnread(0)
    } catch (err) { setError(err.message || '처리하지 못했어요.') }
  }

  return (
    <div className="app">
      <div className="al-head">
        <div style={{ display: 'flex', alignItems: 'center', gap: 4 }}>
          <button className="header-back" onClick={() => navigate(-1)} aria-label="뒤로">‹</button>
          <h1>알림</h1>
        </div>
        <button onClick={readAll} disabled={!unread}>모두 읽음</button>
      </div>
      <div className="al-chips">
        {CHIPS.map(([k, v]) => (
          <button key={k} className={filter === k ? 'on' : ''} onClick={() => setFilter(k)}>{v}</button>
        ))}
      </div>
      <div className="al-list">
        {error && <div className="field-err" style={{ padding: '0 24px' }}>{error}</div>}
        {!loading && !error && items.length === 0 && <div className="al-empty">아직 알림이 없어요</div>}
        {items.map((n) => (
          <div key={n.id} className={'al-row' + (n.is_read ? '' : ' unread')} onClick={() => open(n)}>
            <div
              className="al-avatar"
              style={n.actor && n.actor.profile_image_url
                ? { background: `url(${mediaUrl(n.actor.profile_image_url)}) center / cover` }
                : { background: TINT[n.category] || '#c2aa92' }}
            >
              {!(n.actor && n.actor.profile_image_url) && (n.actor ? n.actor.nickname[0] : '알')}
            </div>
            <div className="al-text">
              <p>
                {TAG[n.category] && <em className="al-tag">{TAG[n.category]}</em>}
                <Message text={n.message} name={n.actor && n.actor.nickname} />
              </p>
              {n.preview && <p className="al-preview">“{n.preview}”</p>}
              <span>{ago(n.created_at)}</span>
            </div>
            {!n.is_read && <i className="al-dot" />}
          </div>
        ))}
      </div>
    </div>
  )
}

export default Alerts
