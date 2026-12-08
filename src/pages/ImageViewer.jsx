import { useEffect, useRef, useState } from 'react'
import { useNavigate, useParams } from 'react-router-dom'
import {
  getArtwork, listArtworks, likeArtwork, unlikeArtwork, mediaUrl,
  listComments, listReplies, addComment, updateComment, deleteComment, likeComment, unlikeComment,
} from '../api'

const ago = (iso) => {
  const s = (Date.now() - new Date(iso).getTime()) / 1000
  if (s < 60) return '방금 전'
  if (s < 3600) return `${Math.floor(s / 60)}분 전`
  if (s < 86400) return `${Math.floor(s / 3600)}시간 전`
  if (s < 86400 * 30) return `${Math.floor(s / 86400)}일 전`
  return iso.slice(0, 10).replace(/-/g, '.')
}
// 서버 댓글 → 화면에서 쓰는 모양
const toRow = (c) => ({
  id: c.id,
  user: c.author ? c.author.nickname : '',
  author: c.is_artist,
  time: ago(c.created_at) + (c.edited_at ? ' · 수정됨' : ''),
  text: c.is_deleted ? '삭제된 댓글입니다.' : c.content,
  likes: c.like_count ?? 0,
  liked: c.is_liked,
  mine: c.can_edit,
  canDelete: c.can_delete,
  deleted: c.is_deleted,
  replyCount: c.reply_count,
  replies: [],
})

// 서버 작품 → 화면에서 쓰는 모양
const adapt = (a) => ({
  id: a.id,
  title: a.title || '무제',
  year: a.year,
  medium: a.medium,
  description: a.description,
  image: `url(${mediaUrl(a.image.url)}) center / contain no-repeat #161412`,
  size: a.width_cm && a.height_cm ? `${a.width_cm} × ${a.height_cm} cm` : '',
  liked: a.is_liked,
  likes: a.like_count ?? 0,
  commentCount: a.comment_count ?? 0,
})

// ───── 작은 아이콘들 ─────
const S = { fill: 'none', stroke: 'currentColor', strokeWidth: 1.8, strokeLinecap: 'round', strokeLinejoin: 'round' }
const Ic = {
  close: (s = 24) => <svg width={s} height={s} viewBox="0 0 24 24" {...S}><path d="M6 6l12 12M18 6L6 18" /></svg>,
  share: <svg width="22" height="22" viewBox="0 0 24 24" {...S}><path d="M12 15V4M8 8l4-4 4 4M5 12v7a1 1 0 0 0 1 1h12a1 1 0 0 0 1-1v-7" /></svg>,
  expand: <svg width="14" height="14" viewBox="0 0 24 24" {...S}><path d="M15 4h5v5M9 20H4v-5M20 4l-6 6M4 20l6-6" /></svg>,
  heart: (on, s = 20) => (
    <svg width={s} height={s} viewBox="0 0 24 24" {...S} fill={on ? 'currentColor' : 'none'}>
      <path d="M12 20s-7-4.4-9-9a5 5 0 0 1 9-3 5 5 0 0 1 9 3c-2 4.6-9 9-9 9z" />
    </svg>
  ),
  comment: <svg width="20" height="20" viewBox="0 0 24 24" {...S}><path d="M21 12a8 8 0 0 1-11.6 7.1L4 20l1-4.6A8 8 0 1 1 21 12z" /></svg>,
  more: <svg width="16" height="16" viewBox="0 0 24 24" fill="currentColor">{[5, 12, 19].map((x) => <circle key={x} cx={x} cy="12" r="1.6" />)}</svg>,
  send: <svg width="14" height="14" viewBox="0 0 24 24" {...S}><path d="M22 2L11 13M22 2l-7 20-4-9-9-4 20-7z" /></svg>,
  chev: (up) => <svg width="12" height="12" viewBox="0 0 24 24" {...S}><path d={up ? 'M6 15l6-6 6 6' : 'M6 9l6 6 6-6'} /></svg>,
}

const COLORS = { jiwoo: '#d9b894', haneul: '#e3996b', sumin: '#99b0c7', hyeon: '#9eb285', 나: '#b8a6cc' }

// 댓글 한 줄 (댓글/답글 공통)
function CommentRow({ c, small, highlight, onLike, onReply, onMenu, toggle }) {
  return (
    <div className={'iv-c' + (small ? ' small' : '') + (highlight ? ' hl' : '')}>
      <div className="iv-av" style={{ background: COLORS[c.user] || '#c9b8a0' }}>{(c.user || '·')[0].toUpperCase()}</div>
      <div className="iv-cb">
        <div className="iv-ch">
          <b>{c.user}</b>
          {c.author && <i className="iv-badge">작가</i>}
          <span>{c.time}</span>
          <em />
          {!c.deleted && <button className="iv-more" onClick={onMenu} aria-label="더보기">{Ic.more}</button>}
        </div>
        <p style={c.deleted ? { color: '#9a8f84', fontStyle: 'italic' } : undefined}>{c.text}</p>
        {!c.deleted && (
          <div className="iv-ca">
            <button className={c.liked ? 'on' : ''} onClick={onLike}>{Ic.heart(c.liked, 13)}<span>{c.likes}</span></button>
            <button onClick={onReply}>답글 달기</button>
          </div>
        )}
        {toggle}
      </div>
    </div>
  )
}

// 10-4 작품 확대 보기 · 10-5~10-7 작품 댓글 시트
function ImageViewer() {
  const { id } = useParams()
  const navigate = useNavigate()
  const [artworks, setArtworks] = useState([])

  useEffect(() => {
    if (artworks.some((a) => a.id === Number(id))) return
    getArtwork(id)
      .then((a) => listArtworks(a.exhibition_id))
      .then((r) => setArtworks(r.items.map(adapt)))
      .catch(() => {})
  }, [id])

  const idx = artworks.findIndex((a) => a.id === Number(id))
  const work = artworks[idx]

  const [zoom, setZoom] = useState(false)
  const [sheet, setSheet] = useState(false)
  const [sort, setSort] = useState('latest') // 'latest' | 'likes'
  const [comments, setComments] = useState([])
  const [total, setTotal] = useState(0)
  const [open, setOpen] = useState(() => new Set()) // 답글을 펼친 댓글
  const [replyTo, setReplyTo] = useState(null) // 답글 달 댓글
  const [editing, setEditing] = useState(null) // 수정 중인 댓글/답글 id
  const [menu, setMenu] = useState(null) // { id, mine, x, y }
  const [text, setText] = useState('')
  const [toast, setToast] = useState('')
  const start = useRef(null)
  const inputRef = useRef(null)
  const [vh, setVh] = useState(null) // 키보드가 올라오면 화면 높이가 줄어들어요
  useEffect(() => {
    const vv = window.visualViewport
    if (!vv) return undefined
    const on = () => setVh(vv.height < window.innerHeight - 80 ? vv.height : null)
    vv.addEventListener('resize', on)
    return () => vv.removeEventListener('resize', on)
  }, [])
  // 답글 달기·수정을 누르면 입력칸에 바로 커서가 가서 키보드가 올라와요
  useEffect(() => {
    if ((replyTo || editing != null) && inputRef.current) inputRef.current.focus()
  }, [replyTo, editing])

  // 댓글 목록을 서버에서 가져와요 (펼쳐 둔 답글도 함께 새로고침)
  const refresh = async (openIds = open) => {
    if (!work) return
    try {
      const r = await listComments(work.id, sort)
      const rows = r.items.map(toRow)
      await Promise.all(
        rows.filter((c) => openIds.has(c.id) && c.replyCount > 0).map(async (c) => {
          c.replies = (await listReplies(c.id)).items.map(toRow)
        }),
      )
      setComments(rows)
      setTotal(r.comment_count)
    } catch { /* 무시 */ }
  }
  useEffect(() => {
    if (!sheet) return
    refresh()
  }, [sheet, sort, work && work.id])

  if (!work) return null

  const flash = (m) => {
    setToast(m)
    setTimeout(() => setToast(''), 2000)
  }
  const shownTotal = sheet ? total : work.commentCount
  const liked = work.liked
  const likeCount = work.likes
  const toggleArtLike = async () => {
    try {
      const r = work.liked ? await unlikeArtwork(work.id) : await likeArtwork(work.id)
      setArtworks((cur) =>
        cur.map((a) => (a.id === work.id ? { ...a, liked: r.is_liked, likes: r.like_count ?? a.likes } : a)),
      )
    } catch { /* 무시 */ }
  }

  // 좌우로 넘기기
  const go = (d) => {
    const next = artworks[idx + d]
    if (next) {
      setZoom(false)
      navigate(`/artworks/${next.id}/view`, { replace: true })
    }
  }
  const onDown = (e) => { start.current = e.clientX }
  const onUp = (e) => {
    if (start.current == null) return
    const dx = e.clientX - start.current
    start.current = null
    if (Math.abs(dx) > 50) go(dx < 0 ? 1 : -1)
    else setZoom(!zoom)
  }

  // ───── 댓글 다루기 ─────
  const patchRow = (cid, fn) =>
    setComments((cs) => cs.map((c) => ({ ...fn(c), replies: c.replies.map(fn) })))
  const like = async (c) => {
    try {
      const r = c.liked ? await unlikeComment(c.id) : await likeComment(c.id)
      patchRow(c.id, (x) => (x.id === c.id ? { ...x, liked: r.is_liked, likes: r.like_count ?? x.likes } : x))
    } catch (err) { flash(err.message || '잠시 후 다시 시도해 주세요.') }
  }
  const sorted = comments
  const find = (cid) => {
    for (const c of comments) {
      if (c.id === cid) return c
      const r = c.replies.find((x) => x.id === cid)
      if (r) return r
    }
    return null
  }

  const send = async () => {
    const t = text.trim()
    if (!t) return
    try {
      if (editing != null) {
        await updateComment(editing, t)
        setEditing(null)
      } else if (replyTo) {
        await addComment(work.id, t, replyTo.id)
        const o = new Set(open)
        // 답글에 답글을 달면 같은 댓글 아래로 붙으니, 그 댓글을 펼쳐 줘요
        const parent = comments.find((c) => c.id === replyTo.id || c.replies.some((r) => r.id === replyTo.id))
        o.add(parent ? parent.id : replyTo.id)
        setOpen(o)
        setReplyTo(null)
        setText('')
        await refresh(o)
        return
      } else {
        await addComment(work.id, t)
      }
      setText('')
      await refresh()
    } catch (err) {
      flash(err.message || '댓글을 남기지 못했어요.')
    }
  }

  const removeComment = async (cid) => {
    try {
      await deleteComment(cid)
      flash('댓글을 삭제했어요')
      await refresh()
    } catch (err) { flash(err.message || '삭제하지 못했어요.') }
  }

  const toggleReplies = async (c) => {
    const n = new Set(open)
    if (n.has(c.id)) {
      n.delete(c.id)
      setOpen(n)
      return
    }
    n.add(c.id)
    setOpen(n)
    try {
      const r = await listReplies(c.id)
      setComments((cs) => cs.map((x) => (x.id === c.id ? { ...x, replies: r.items.map(toRow) } : x)))
    } catch { /* 무시 */ }
  }

  const openMenu = (e, c) => {
    e.stopPropagation()
    const box = e.currentTarget.getBoundingClientRect()
    const root = e.currentTarget.closest('.iv').getBoundingClientRect()
    setMenu({ id: c.id, mine: !!c.mine, canDelete: !!c.canDelete, x: box.right - root.left, y: box.bottom - root.top })
  }

  const share = () => {
    try { navigator.clipboard.writeText(window.location.href) } catch { /* 무시 */ }
    flash('링크가 복사됐어요!')
  }

  const row = (c, small) => (
    <CommentRow
      key={c.id}
      c={c}
      small={small}
      highlight={replyTo && replyTo.id === c.id}
      onLike={() => like(c)}
      onReply={() => { setEditing(null); setReplyTo(c) }}
      onMenu={(e) => openMenu(e, c)}
      toggle={
        !small && c.replyCount > 0 && (
          <button className="iv-toggle" onClick={() => toggleReplies(c)}>
            {open.has(c.id) ? '답글 접기' : `답글 ${c.replyCount}개 보기`}
            {Ic.chev(open.has(c.id))}
          </button>
        )
      }
    />
  )

  return (
    <div className="iv" style={vh ? { bottom: 'auto', height: vh } : undefined} onClick={() => menu && setMenu(null)}>
      <div className="iv-top">
        <button onClick={() => navigate(-1)} aria-label="닫기">{Ic.close()}</button>
        <span>{idx + 1} / {artworks.length}</span>
        <button onClick={share} aria-label="공유">{Ic.share}</button>
      </div>

      <div className="iv-stage" onPointerDown={onDown} onPointerUp={onUp}>
        <div className="iv-img" style={{ background: work.image, transform: zoom ? 'scale(1.8)' : 'none' }} />
        <div className="iv-hint">{Ic.expand}<span>두 손가락으로 확대 · 좌우로 넘기기</span></div>
      </div>

      <div className="iv-pager">
        {artworks.map((a, i) => <i key={a.id} className={i === idx ? 'on' : ''} />)}
      </div>

      <div className="iv-info">
        <h1>{work.title}</h1>
        <div className="iv-meta">{[work.year, work.medium, work.size].filter(Boolean).join(' · ')}</div>
        <p>{work.description}</p>
        <div className="iv-actions">
          <button onClick={toggleArtLike}>{Ic.heart(liked)}<span>{likeCount}</span></button>
          <button onClick={() => setSheet(true)}>{Ic.comment}<span>{shownTotal}</span></button>
        </div>
      </div>

      {/* 10-5~10-7 댓글 시트 */}
      {sheet && (
        <>
          <div className="iv-dim" onClick={() => setSheet(false)} />
          <div className="iv-sheet">
            <i className="iv-handle" />
            <div className="iv-sh">
              <div><b>댓글</b><em>{shownTotal}</em></div>
              <button onClick={() => setSheet(false)} aria-label="닫기">{Ic.close(22)}</button>
            </div>
            <div className="iv-ref">
              <div className="iv-rthumb" style={{ background: work.image }} />
              <div><b>{work.title}</b><span>{idx + 1} / {artworks.length} · {work.medium}</span></div>
            </div>
            <div className="iv-div" />
            <div className="iv-sort">
              <button className={sort === 'latest' ? 'on' : ''} onClick={() => setSort('latest')}>최신순</button>
              <button className={sort === 'likes' ? 'on' : ''} onClick={() => setSort('likes')}>좋아요순</button>
            </div>

            <div className="iv-list">
              {sorted.length === 0 && <div className="iv-empty">첫 댓글을 남겨 보세요</div>}
              {sorted.map((c) => (
                <div className="iv-thread" key={c.id}>
                  {row(c, false)}
                  {open.has(c.id) && c.replies.length > 0 && (
                    <div className="iv-replies">{c.replies.map((r) => row(r, true))}</div>
                  )}
                </div>
              ))}
            </div>

            <div className="iv-bar">
              {(replyTo || editing != null) && (
                <div className="iv-chip">
                  <span>{editing != null ? '댓글 수정 중' : `${replyTo.user} 님에게 답글 남기는 중`}</span>
                  <button onClick={() => { setReplyTo(null); setEditing(null); setText('') }} aria-label="취소">{Ic.close(14)}</button>
                </div>
              )}
              <div className="iv-in">
                <div className="iv-av" style={{ background: COLORS['나'] }}>나</div>
                <div className="iv-field">
                  <input
                    ref={inputRef}
                    enterKeyHint="send"
                    value={text}
                    placeholder="댓글을 남겨주세요..."
                    onChange={(e) => setText(e.target.value)}
                    onKeyDown={(e) => e.key === 'Enter' && !e.nativeEvent.isComposing && send()}
                  />
                  <button className={text.trim() ? 'on' : ''} onClick={send} aria-label="보내기">{Ic.send}</button>
                </div>
              </div>
            </div>
          </div>
        </>
      )}

      {/* ⋯ 메뉴: 내 댓글은 수정/삭제, 남의 댓글은 신고 */}
      {menu && (
        <div className="iv-pop" style={{ left: menu.x - 100, top: menu.y + 4 }} onClick={(e) => e.stopPropagation()}>
          {menu.mine && (
            <button onClick={() => {
              const c = find(menu.id)
              setReplyTo(null); setEditing(menu.id); setText(c ? c.text : ''); setMenu(null)
            }}>수정</button>
          )}
          {(menu.mine || menu.canDelete) && (
            <button className="danger" onClick={() => { removeComment(menu.id); setMenu(null) }}>삭제</button>
          )}
          {!menu.mine && !menu.canDelete && (
            <button onClick={() => { setMenu(null); flash('신고가 접수되었어요') }}>신고</button>
          )}
        </div>
      )}

      {toast && <div className="toast">{toast}</div>}
    </div>
  )
}

export default ImageViewer
