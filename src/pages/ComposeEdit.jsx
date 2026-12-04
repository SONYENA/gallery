import { useEffect, useRef, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import Button from '../components/Button'
import Modal from '../components/Modal'
import Icon from '../components/Icon'
import Markdown from '../markdown'
import { getBlocks, saveBlocks, saveBasicInfo, listMyArtworks, importArtworks, mediaUrl } from '../api'
import { getExId } from '../exhibitionFlow'

// ───── 작은 아이콘들 (피그마 D4) ─────
const S = { fill: 'none', stroke: 'currentColor', strokeWidth: 1.8, strokeLinecap: 'round', strokeLinejoin: 'round' }
const Ic = {
  drag: (
    <svg width="18" height="18" viewBox="0 0 24 24" fill="currentColor">
      {[8, 16].flatMap((x) => [6, 12, 18].map((y) => <circle key={x + '-' + y} cx={x} cy={y} r="1.5" />))}
    </svg>
  ),
  more: (
    <svg width="18" height="18" viewBox="0 0 24 24" fill="currentColor">
      {[5, 12, 19].map((x) => <circle key={x} cx={x} cy="12" r="1.6" />)}
    </svg>
  ),
  lock: <svg width="16" height="16" viewBox="0 0 24 24" {...S}><rect x="5" y="11" width="14" height="9" rx="2" /><path d="M8 11V8a4 4 0 0 1 8 0v3" /></svg>,
  pen: <svg width="18" height="18" viewBox="0 0 24 24" {...S}><path d="M4 20h4L19 9l-4-4L4 16v4z" /><path d="M13 7l4 4" /></svg>,
  image: <svg width="18" height="18" viewBox="0 0 24 24" {...S}><rect x="3" y="4" width="18" height="16" rx="2" /><circle cx="9" cy="10" r="1.6" /><path d="M4 18l5-5 4 4 3-3 4 4" /></svg>,
  copy: <svg width="18" height="18" viewBox="0 0 24 24" {...S}><rect x="8" y="8" width="12" height="12" rx="2" /><path d="M16 8V6a2 2 0 0 0-2-2H6a2 2 0 0 0-2 2v8a2 2 0 0 0 2 2h2" /></svg>,
  menu: <svg width="18" height="18" viewBox="0 0 24 24" {...S}><path d="M4 7h16M4 12h16M4 17h16" /></svg>,
  trash: <svg width="18" height="18" viewBox="0 0 24 24" {...S}><path d="M4 7h16M10 11v6M14 11v6M6 7l1 12a2 2 0 0 0 2 2h6a2 2 0 0 0 2-2l1-12M9 7V4h6v3" /></svg>,
}

const STYLE_LABEL = { quote: '인용형', body: '본문형', heading: '제목형' }

// 서버 블록 → 화면에서 쓰는 모양
const fromServer = (b) => {
  if (b.type === 'artwork') return { id: b.id, type: 'artwork', artworkId: b.artwork.id, title: b.artwork.title, image: b.artwork.image_url }
  if (b.type === 'text') return { id: b.id, type: 'text', style: b.text.style, text: b.text.content, center: b.text.align === 'center' }
  return { id: b.id, type: 'divider', style: b.divider.style }
}
// 화면 블록 → 서버로 보낼 모양 (빈 글은 빼요)
const toServer = (b) => {
  if (b.type === 'artwork') return { type: 'artwork', artwork_id: b.artworkId }
  if (b.type === 'text') return { type: 'text', style: b.style, content: b.text.trim(), align: b.center ? 'center' : 'left' }
  return { type: 'divider', style: b.style || 'line' }
}

// 글 미리보기 (D4-3, 방문자에게 보이는 모습)
function TextPreview({ block }) {
  const cls = ['cp-pv', 'cp-pv-' + block.style]
  if (block.center) cls.push('c')
  return (
    <div className={cls.join(' ')}>
      {block.style === 'quote' && <i className="cp-bar" />}
      <p>{block.text ? <Markdown text={block.text} /> : '내용을 입력해 주세요'}</p>
    </div>
  )
}

// D4 전시 구성 편집 · D4-2 블록 추가 시트 · D4-3 글 블록 입력 · C6 나가기 팝업
function ComposeEdit() {
  const navigate = useNavigate()
  const exId = getExId()
  const [intro, setIntro] = useState('')
  const [introSaved, setIntroSaved] = useState('')
  const [blocks, setBlocks] = useState([])
  const [saving, setSaving] = useState(false)
  const [loadError, setLoadError] = useState('')
  const area = useRef(null)
  const [sheet, setSheet] = useState(null) // null | 'artwork' | 'text' | 'divider' (눌러서 연 버튼)
  const [editing, setEditing] = useState(null) // null | 'intro' | 블록 id
  const [menuId, setMenuId] = useState(null) // ⋯ 메뉴가 열린 블록
  const [dragId, setDragId] = useState(null)
  const [overIdx, setOverIdx] = useState(null)
  const [showExit, setShowExit] = useState(false)
  const [toast, setToast] = useState('')
  const [pick, setPick] = useState(null) // 내 작품 불러오기 시트 { items, sel:Set, busy }

  const flash = (msg) => {
    setToast(msg)
    setTimeout(() => setToast(''), 2000)
  }

  // 서버에서 전시 구성을 가져와요
  useEffect(() => {
    if (!exId) {
      setLoadError('먼저 전시회를 만들어 주세요.')
      return
    }
    getBlocks(exId)
      .then((r) => {
        setIntro(r.intro || '')
        setIntroSaved(r.intro || '')
        setBlocks(r.items.map(fromServer))
      })
      .catch((err) => setLoadError(err.message || '전시 구성을 불러오지 못했어요.'))
  }, [exId])

  // 저장: 전체 블록을 순서대로 보내요 (소개글은 전시 소개로 따로 저장)
  const save = async () => {
    if (!exId || saving) return false
    setSaving(true)
    try {
      const r = await saveBlocks(exId, blocks.filter((b) => b.type !== 'text' || b.text.trim()).map(toServer))
      setBlocks(r.items.map(fromServer))
      if (intro !== introSaved) {
        await saveBasicInfo(exId, { description: intro.trim() || null })
        setIntroSaved(intro)
      }
      return true
    } catch (err) {
      flash(err.message || '저장하지 못했어요.')
      return false
    } finally {
      setSaving(false)
    }
  }
  const saveAndStay = async () => { if (await save()) flash('저장되었어요') }
  const goPreview = async () => { if (await save()) navigate(`/exhibitions/${exId}?preview=1`) }
  const leave = async (withSave) => {
    if (withSave && !(await save())) return
    // 임시저장하고 나가기는 작성 화면을 완전히 나가요 (홈으로). 저장 안 하고 나가기는 작품 관리로 돌아가요
    if (withSave) return navigate('/')
    navigate(exId ? `/exhibitions/${exId}/artworks` : '/')
  }

  // ───── 블록 다루기 ─────
  const patch = (id, p) => setBlocks(blocks.map((b) => (b.id === id ? { ...b, ...p } : b)))
  const removeBlock = (id) => setBlocks(blocks.filter((b) => b.id !== id))
  const moveBlock = (id, dir) => {
    const i = blocks.findIndex((b) => b.id === id)
    const j = i + dir
    if (j < 0 || j >= blocks.length) return
    const next = [...blocks]
    ;[next[i], next[j]] = [next[j], next[i]]
    setBlocks(next)
  }
  const dropAt = (idx) => {
    if (dragId == null) return
    const from = blocks.findIndex((b) => b.id === dragId)
    if (from < 0) return
    const next = [...blocks]
    const [item] = next.splice(from, 1)
    next.splice(idx > from ? idx - 1 : idx, 0, item)
    setBlocks(next)
    setDragId(null)
    setOverIdx(null)
  }

  // ───── 내 작품 불러오기 (다른 전시회 작품을 복사해 와요) ─────
  const openImport = async () => {
    setPick({ items: null, sel: [], busy: false })
    try {
      const r = await listMyArtworks(exId)
      setPick({ items: r.items, sel: [], busy: false })
    } catch (err) {
      setPick(null)
      flash(err.message || '작품 목록을 불러오지 못했어요.')
    }
  }
  const togglePick = (id) => setPick((p) => ({ ...p, sel: p.sel.includes(id) ? p.sel.filter((x) => x !== id) : [...p.sel, id] }))
  const doImport = async () => {
    if (!pick || pick.sel.length === 0) return
    setPick({ ...pick, busy: true })
    try {
      if (!(await save())) { setPick({ ...pick, busy: false }); return } // 지금 편집 중인 내용을 먼저 저장
      await importArtworks(exId, pick.sel)
      const r = await getBlocks(exId) // 서버가 새 작품을 맨 뒤에 붙여 줘요
      setBlocks(r.items.map(fromServer))
      flash(`${pick.sel.length}점을 불러왔어요`)
      setPick(null)
    } catch (err) {
      setPick((p) => ({ ...p, busy: false }))
      flash(err.message || '불러오지 못했어요.')
    }
  }

  const addBlock = (kind) => {
    setSheet(null)
    if (kind === 'upload') return navigate('/artworks/new')
    if (kind === 'import') return openImport()
    if (kind === 'text') {
      const b = { id: `n${Date.now()}`, type: 'text', style: 'quote', text: '' }
      setBlocks([...blocks, b])
      return setEditing(b.id)
    }
    setBlocks([...blocks, { id: `n${Date.now()}`, type: 'divider', style: 'line' }])
  }

  const artNo = (id) => {
    const n = blocks.filter((b) => b.type === 'artwork').findIndex((b) => b.id === id) + 1
    return String(n).padStart(2, '0')
  }

  // ───── D4-3 글 블록 입력 화면 ─────
  if (editing != null) {
    const isIntro = editing === 'intro'
    const block = isIntro ? { style: 'body', text: intro } : blocks.find((b) => b.id === editing)
    if (!block) {
      setEditing(null)
      return null
    }
    const setText = (text) => (isIntro ? setIntro(text) : patch(editing, { text }))
    // 고른 글자를 마크다운 기호로 감싸요 (고른 게 없으면 예시 글자를 넣어요)
    const wrap = (left, right, hint) => {
      const el = area.current
      const s0 = el ? el.selectionStart : block.text.length
      const e0 = el ? el.selectionEnd : block.text.length
      const sel = block.text.slice(s0, e0) || hint
      setText((block.text.slice(0, s0) + left + sel + right + block.text.slice(e0)).slice(0, 500))
      requestAnimationFrame(() => {
        if (!el) return
        el.focus()
        el.setSelectionRange(s0 + left.length, s0 + left.length + sel.length)
      })
    }
    const keep = (e) => e.preventDefault() // 버튼을 눌러도 글 입력칸의 선택이 풀리지 않게
    const done = () => {
      // 빈 글은 저장하지 않고 지워요
      if (!isIntro && !block.text.trim()) removeBlock(editing)
      setEditing(null)
    }
    return (
      <div className="app no-tab cp">
        <div className="navbar">
          <button className="navbar-btn" onClick={done} aria-label="뒤로"><Icon name="back" size={22} /></button>
          <div className="navbar-title">{isIntro ? '전시 소개글 편집' : '글 블록 편집'}</div>
          <div className="navbar-btn" />
        </div>
        <div className="cp-body">
          {!isIntro && (
            <div className="cp-group">
              <b>글 스타일</b>
              <div className="cp-seg">
                {Object.entries(STYLE_LABEL).map(([k, v]) => (
                  <button key={k} className={block.style === k ? 'on' : ''} onClick={() => patch(editing, { style: k })}>{v}</button>
                ))}
              </div>
            </div>
          )}

          <div className="cp-group">
            <b className="m">내용</b>
            <div className="cp-area">
              <textarea
                ref={area}
                autoFocus
                value={block.text}
                maxLength={500}
                placeholder="글을 입력하세요"
                onChange={(e) => setText(e.target.value)}
              />
              <span>{block.text.length} / 500</span>
            </div>
          </div>

          {!isIntro && (
            <div className="cp-fmt">
              <button onMouseDown={keep} onClick={() => wrap('**', '**', '굵게')}><b>B</b></button>
              <button onMouseDown={keep} onClick={() => wrap('*', '*', '기울임')} style={{ fontStyle: 'italic' }}>I</button>
              <button className={block.center ? 'on' : ''} onClick={() => patch(editing, { center: !block.center })}>가운데 정렬</button>
              <button onMouseDown={keep} onClick={() => wrap('[', '](https://)', '링크 이름')}>링크</button>
            </div>
          )}

          <div className="cp-group">
            <b>미리보기 (방문자에게 보이는 모습)</b>
            <TextPreview block={block} />
          </div>

          <div className="up-fill" />
          <div className="cp-actions">
            {!isIntro && (
              <button className="cp-del" onClick={() => { removeBlock(editing); setEditing(null) }}>
                {Ic.trash}삭제
              </button>
            )}
            <Button onClick={done}>완료</Button>
          </div>
        </div>
      </div>
    )
  }

  // ───── D4 전시 구성 편집 ─────
  return (
    <div className="app no-tab cp" onClick={() => menuId != null && setMenuId(null)}>
      <div className="navbar">
        <button className="navbar-btn" onClick={() => setShowExit(true)} aria-label="뒤로"><Icon name="back" size={22} /></button>
        <div className="navbar-title">전시 구성 편집</div>
        <div className="cp-nav-right">
          <button className="cp-save" onClick={() => leave(true)} disabled={saving}>임시저장</button>
          <button className="navbar-btn" onClick={goPreview} aria-label="미리보기"><Icon name="eye" size={22} /></button>
        </div>
      </div>

      <div className="cp-body">
        <p className="cp-guide">작품과 글을 끌어서 순서를 바꾸고,<br />아래 버튼으로 블록을 추가해요. 글은 탭해서 입력해요.</p>

        {loadError && <div className="field-err">{loadError}</div>}
        <div className="cp-blocks" onDragOver={(e) => e.preventDefault()}>
          {/* 맨 위 고정 소개글 */}
          <div className="cp-intro" onClick={() => setEditing('intro')}>
            <span className="cp-ic">{Ic.lock}</span>
            <div className="cp-t">
              <b>전시 소개글 (맨 위 고정)</b>
              <span>{intro ? (intro.length > 18 ? intro.slice(0, 18) + '…' : intro) : '탭해서 소개글을 적어 주세요'}</span>
            </div>
            <span className="cp-ic">{Ic.pen}</span>
          </div>

          {blocks.map((b, i) => (
            <div key={b.id}>
              {dragId != null && overIdx === i && dragId !== b.id && <div className="cp-drop" />}
              <div
                className={'cp-block' + (dragId === b.id ? ' dragging' : '')}
                draggable
                onDragStart={() => setDragId(b.id)}
                onDragEnd={() => { setDragId(null); setOverIdx(null) }}
                onDragOver={(e) => { e.preventDefault(); if (overIdx !== i) setOverIdx(i) }}
                onDrop={(e) => { e.preventDefault(); dropAt(i) }}
              >
                <span className="cp-ic drag">{Ic.drag}</span>

                {b.type === 'artwork' && (
                  <>
                    <div className="cp-thumb" style={{ background: `#f1ebe3 url(${mediaUrl(b.image)}) center / cover` }} />
                    <div className="cp-t">
                      <b>{artNo(b.id)}&nbsp;&nbsp;{b.title || '무제'}</b>
                      <span>작품</span>
                    </div>
                  </>
                )}
                {b.type === 'text' && (
                  <button className="cp-textrow" onClick={() => setEditing(b.id)}>
                    <div className="cp-thumb text">{Ic.pen}</div>
                    <div className="cp-t">
                      <b className="serif">{b.text ? b.text.replace(/[*\[\]]|\(https?:[^)]*\)/g, '') : '내용을 입력해 주세요'}</b>
                      <span>글 · {STYLE_LABEL[b.style]}</span>
                    </div>
                  </button>
                )}
                {b.type === 'divider' && (
                  <>
                    <div className="cp-thumb text">{Ic.menu}</div>
                    <div className="cp-t">
                      <b>구분선 · 여백</b>
                      <span>장면 나누기</span>
                    </div>
                  </>
                )}

                <button
                  className="cp-ic more"
                  aria-label="더보기"
                  onClick={(e) => { e.stopPropagation(); setMenuId(menuId === b.id ? null : b.id) }}
                >
                  {Ic.more}
                </button>

                {menuId === b.id && (
                  <div className="cp-menu" onClick={(e) => e.stopPropagation()}>
                    {b.type === 'text' && <button onClick={() => { setMenuId(null); setEditing(b.id) }}>편집</button>}
                    <button disabled={i === 0} onClick={() => { moveBlock(b.id, -1); setMenuId(null) }}>위로</button>
                    <button disabled={i === blocks.length - 1} onClick={() => { moveBlock(b.id, 1); setMenuId(null) }}>아래로</button>
                    {b.type !== 'artwork' && <button className="danger" onClick={() => { removeBlock(b.id); setMenuId(null) }}>삭제</button>}
                  </div>
                )}
              </div>
            </div>
          ))}
          {/* 맨 끝에 놓기 */}
          <div
            className="cp-end"
            onDragOver={(e) => { e.preventDefault(); if (overIdx !== blocks.length) setOverIdx(blocks.length) }}
            onDrop={(e) => { e.preventDefault(); dropAt(blocks.length) }}
          >
            {dragId != null && overIdx === blocks.length && <div className="cp-drop" />}
          </div>
        </div>

        <div className="cp-add">
          <button onClick={() => addBlock('upload')}>{Ic.image}<span>+ 작품</span></button>
          <button onClick={() => addBlock('text')}>{Ic.pen}<span>+ 글</span></button>
          <button onClick={() => addBlock('divider')}>{Ic.menu}<span>+ 구분선</span></button>
        </div>
        <button className="cp-import-link" onClick={() => addBlock('import')}>이미 올린 내 작품 불러오기</button>

        <div className="up-fill" />
        <div className="cp-actions">
          <Button onClick={goPreview} disabled={saving}>{saving ? '저장 중…' : '저장하고 미리보기'}</Button>
        </div>
      </div>


      {/* D4-2 내 작품 불러오기 */}
      {pick && (
        <div className="cp-dim" onClick={() => !pick.busy && setPick(null)}>
          <div className="cp-sheet" style={{ maxHeight: '80vh' }} onClick={(e) => e.stopPropagation()}>
            <h2>내 작품 불러오기</h2>
            <p>다른 전시회의 작품을 복사해 와요. 원본은 그대로 남아요.</p>
            <div style={{ overflowY: 'auto', display: 'grid', gridTemplateColumns: '1fr 1fr 1fr', gap: 8 }}>
              {pick.items === null && <p style={{ gridColumn: '1 / -1' }}>불러오는 중…</p>}
              {pick.items && pick.items.length === 0 && <p style={{ gridColumn: '1 / -1' }}>불러올 작품이 아직 없어요.</p>}
              {pick.items && pick.items.map((a) => {
                const on = pick.sel.includes(a.id)
                return (
                  <button key={a.id} type="button" onClick={() => togglePick(a.id)} style={{ position: 'relative', border: on ? '2px solid var(--brown)' : '2px solid transparent', borderRadius: 10, padding: 0, background: 'none', textAlign: 'left', cursor: 'pointer' }}>
                    <div style={{ height: 86, borderRadius: 8, background: `#f1ebe3 url(${mediaUrl(a.image_url)}) center / cover` }} />
                    <div style={{ fontSize: 11, fontWeight: 600, marginTop: 4, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>{a.title || '무제'}</div>
                    <div style={{ fontSize: 10, color: 'var(--sub)', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>{a.exhibition_title || '제목 없는 전시'}</div>
                    {on && <span style={{ position: 'absolute', top: 6, right: 6, width: 18, height: 18, borderRadius: 9, background: 'var(--brown)', color: '#fff', fontSize: 11, display: 'flex', alignItems: 'center', justifyContent: 'center' }}>✓</span>}
                  </button>
                )
              })}
            </div>
            <Button onClick={doImport} disabled={pick.busy || pick.sel.length === 0}>
              {pick.busy ? '불러오는 중…' : pick.sel.length ? `${pick.sel.length}점 불러오기` : '작품을 골라 주세요'}
            </Button>
            <button className="cp-cancel" onClick={() => setPick(null)} disabled={pick.busy}>취소</button>
          </div>
        </div>
      )}

      {/* C6 나가기 팝업 */}
      {showExit && (
        <Modal
          title="작성 중인 전시를 저장할까요?"
          desc="저장하지 않고 나가면 지금까지 작성한 내용이 사라져요."
        >
          <Button onClick={() => leave(true)}>임시저장하고 나가기</Button>
          <Button variant="secondary" onClick={() => leave(false)}>저장하지 않고 나가기</Button>
          <button className="text-link" onClick={() => setShowExit(false)}>계속 작성하기</button>
        </Modal>
      )}

      {toast && <div className="toast">{toast}</div>}
    </div>
  )
}

export default ComposeEdit
