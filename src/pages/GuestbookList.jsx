import { useEffect, useRef, useState } from 'react'
import { useParams } from 'react-router-dom'
import NavBar from '../components/NavBar'
import Icon from '../components/Icon'
import { getGuestbook, addGuestbook, updateGuestbook, deleteGuestbook, likeGuestbook, unlikeGuestbook } from '../api'

const dot = (d) => d.replace(/-/g, '.')
const ago = (iso) => {
  const s = (Date.now() - new Date(iso).getTime()) / 1000
  if (s < 60) return '방금 전'
  if (s < 3600) return `${Math.floor(s / 60)}분 전`
  if (s < 86400) return `${Math.floor(s / 3600)}시간 전`
  if (s < 86400 * 30) return `${Math.floor(s / 86400)}일 전`
  return dot(iso.slice(0, 10))
}

// 12 방명록
function GuestbookList() {
  const { id } = useParams()
  const [list, setList] = useState([])
  const [total, setTotal] = useState(0)
  const [sort, setSort] = useState('최신순')
  const [text, setText] = useState('')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const [editing, setEditing] = useState(null) // 수정 중인 글 id (작품 댓글과 같은 방식: 입력창에서 고쳐요)
  const inputRef = useRef(null)

  const load = (s = sort) =>
    getGuestbook(id, s === '좋아요순' ? 'likes' : 'latest')
      .then((r) => {
        setList(r.items)
        setTotal(r.total)
      })
      .catch((err) => setError(err.message || '방명록을 불러오지 못했어요.'))

  useEffect(() => {
    load(sort)
  }, [id, sort])

  const add = async () => {
    if (!text.trim() || busy) return
    setError('')
    setBusy(true)
    try {
      if (editing != null) await updateGuestbook(editing, text.trim())
      else await addGuestbook(id, text.trim())
      setText('')
      setEditing(null)
      await load(sort)
    } catch (err) {
      setError(err.message || (editing != null ? '수정하지 못했어요.' : '방명록을 남기지 못했어요.'))
    } finally {
      setBusy(false)
    }
  }

  const like = async (g) => {
    try {
      const r = g.is_liked ? await unlikeGuestbook(g.id) : await likeGuestbook(g.id)
      setList((cur) =>
        cur.map((x) => (x.id === g.id ? { ...x, is_liked: r.is_liked, like_count: r.like_count ?? x.like_count } : x)),
      )
    } catch (err) {
      setError(err.message || '좋아요를 처리하지 못했어요.')
    }
  }

  const startEdit = (g) => {
    setEditing(g.id)
    setText(g.content)
    inputRef.current?.focus()
  }
  const cancelEdit = () => { setEditing(null); setText('') }

  const remove = async (g) => {
    if (!window.confirm('방명록을 삭제할까요?')) return
    try {
      if (editing === g.id) cancelEdit()
      await deleteGuestbook(g.id)
      await load(sort)
    } catch (err) {
      setError(err.message || '삭제하지 못했어요.')
    }
  }

  return (
    <div className="app no-tab">
      <NavBar title={`방명록 ${total}`} />
      <div className="gb-body">
        <div className="gb-sort">
          {['최신순', '좋아요순'].map((s) => (
            <button key={s} className={sort === s ? 'on' : ''} onClick={() => setSort(s)}>{s}</button>
          ))}
        </div>

        {editing != null && (
          <div className="gb-editing">
            <span>방명록 수정 중</span>
            <button onClick={cancelEdit}>취소</button>
          </div>
        )}
        <div className="gb-write">
          <input
            ref={inputRef}
            placeholder="방명록을 남겨주세요..."
            value={text}
            onChange={(e) => setText(e.target.value)}
            onKeyDown={(e) => e.key === 'Enter' && !e.nativeEvent.isComposing && add()}
          />
          <button onClick={add} aria-label={editing != null ? '수정' : '등록'} disabled={!text.trim() || busy}>
            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="#8b6f55" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round"><path d="M4 20l4-1 11-11a2.100 2.100 0 0 0-3-3L5 16z" /></svg>
          </button>
        </div>

        {error && <div className="field-err">{error}</div>}

        {list.length === 0 && <p className="empty">아직 방명록이 없어요.</p>}
        {list.map((c) => (
          <div className="gb-entry" key={c.id}>
            <div className="gb-head">
              <div className="gb-avatar">{(c.author.nickname || '?')[0].toUpperCase()}</div>
              <b>{c.author.nickname}</b>
              <span>{ago(c.created_at)}{c.edited_at ? ' · 수정됨' : ''}</span>
            </div>
            <p>{c.content}</p>
            <button className={c.is_liked ? 'gb-like on' : 'gb-like'} onClick={() => like(c)}>
              <Icon name="heart" size={14} />{c.like_count != null ? ` ${c.like_count}` : ''}
            </button>
            {c.can_edit && (
              <button className="gb-like" onClick={() => startEdit(c)}>수정</button>
            )}
            {c.can_delete && (
              <button className="gb-like" onClick={() => remove(c)}>삭제</button>
            )}
          </div>
        ))}
      </div>
    </div>
  )
}

export default GuestbookList