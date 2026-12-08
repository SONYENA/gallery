import { useEffect, useRef, useState } from 'react'
import { useParams, useNavigate, useSearchParams } from 'react-router-dom'
import Header from '../components/Header'
import Markdown from '../markdown'
import { player, usePlayer } from '../lib/player'
import { copyShareLink } from '../lib/share'
import { getExhibition, listArtworks, getBlocks, likeExhibition, unlikeExhibition, listGuestbook, addGuestbook, getProfile, getAuthorExhibitions, follow, unfollow, mediaUrl, toTrack, sendPresence, CATEGORY } from '../api'

const FALLBACK = 'linear-gradient(180deg, #e8ddd0, #c2aa92)'
const THEME_BG = { modern_white: '#ffffff', warm_beige: '#f5f0e8', dark_gallery: '#2b2a28', classic_wood: '#b88b5e' }
const FRAME_COLOR = { none: 'transparent', black: '#222', wood: '#8b5e3c', gold: '#c9a227' }
const MAT_PX = { none: 0, narrow: 6, normal: 14, wide: 24 }
const SIZE_W = { small: '58%', medium: '80%', large: '100%' } // 가로 상한
const SIZE_H = { small: 230, medium: 320, large: 420 } // 세로 상한

const dot = (d) => (d ? d.replace(/-/g, '.') : '')
const lum = (hex) => {
  const n = parseInt(hex.slice(1), 16)
  const f = (c) => { c /= 255; return c <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4 }
  return 0.2126 * f(n >> 16) + 0.7152 * f((n >> 8) & 255) + 0.0722 * f(n & 255)
}
const isDark = (hex) => lum(hex) < 0.18 // 흰 글씨가 더 잘 보이는 배경
const isMid = (hex) => lum(hex) >= 0.18 && lum(hex) < 0.45 // 우드 같은 중간 톤 → 더 진한 글씨
const ago = (iso) => {
  const s = (Date.now() - new Date(iso).getTime()) / 1000
  if (s < 60) return '방금 전'
  if (s < 3600) return `${Math.floor(s / 60)}분 전`
  if (s < 86400) return `${Math.floor(s / 3600)}시간 전`
  if (s < 86400 * 30) return `${Math.floor(s / 86400)}일 전`
  return dot(iso.slice(0, 10))
}

// 작품 하나. 스포트라이트가 켜진 작품은 화면 가운데로 올 때 조명이 켜져요
function WorkItem({ work, index, layout, accent, onOpen }) {
  const st = work.style
  const ref = useRef(null)
  const [lit, setLit] = useState(false)

  useEffect(() => {
    if (!st.spotlight || !ref.current) return undefined
    const io = new IntersectionObserver(([e]) => setLit(e.isIntersecting), {
      rootMargin: '-30% 0px -30% 0px',
      threshold: 0,
    })
    io.observe(ref.current)
    return () => io.disconnect()
  }, [st.spotlight])

  const right = st.caption_position === 'right'
  const caption = st.caption_position !== 'hidden' && (
    <div style={right ? { flex: '1 1 0', minWidth: 0 } : { width: '100%', textAlign: 'center' }}>
      <div className="work-no" style={{ color: accent }}>{String(index + 1).padStart(2, '0')}</div>
      <div className="work-title">{work.title || '무제'}</div>
      <div className="ex-meta">{[work.year, work.medium].filter(Boolean).join(' · ')}</div>
      {work.description && <p className="work-desc">{work.description}</p>}
    </div>
  )

  // 사진 비율은 그대로 두고, 액자·매트가 사진에 딱 맞게 감싸요. 크기는 '작게/보통/크게'의 상한만 달라요.
  return (
    <div className="work" style={{ minWidth: 0 }}>
      <div style={{ display: 'flex', flexDirection: right ? 'row' : 'column', alignItems: right ? 'center' : 'stretch', gap: 12 }}>
        <div
          className={'sp-stage' + (st.spotlight ? (lit ? ' sp lit' : ' sp') : '')}
          ref={ref}
          style={{ marginBottom: 0, flex: right ? '0 1 62%' : undefined, minWidth: 0, display: 'flex', justifyContent: 'center' }}
        >
          {st.spotlight && <i className="sp-wash" />}
          {st.spotlight && <i className="sp-beam" />}
          <div
            className="sp-frame"
            style={{
              maxWidth: SIZE_W[st.display_size],
              margin: '0 auto',
              boxSizing: 'border-box',
              border: st.frame === 'none' ? 'none' : `6px solid ${FRAME_COLOR[st.frame]}`,
              padding: MAT_PX[st.mat],
              background: st.mat === 'none' ? 'transparent' : '#fff',
            }}
          >
            <img
              className="work-image"
              src={mediaUrl(work.image.url)}
              alt={work.title || '무제'}
              onClick={onOpen}
              style={{ display: 'block', width: 'auto', height: 'auto', maxWidth: '100%', maxHeight: SIZE_H[st.display_size], margin: '0 auto', borderRadius: 0 }}
            />
          </div>
        </div>
        {caption}
      </div>
    </div>
  )
}

function ExhibitionDetail() {
  const { id } = useParams()
  const [search] = useSearchParams()
  const isPreview = search.get('preview') === '1' // 작품 완료 후 미리보기
  const entered = search.get('enter') === '1' // 입장 연출(포스터)에서 들어옴 → 어둠이 걷히며 시작
  const navigate = useNavigate()
  const [ex, setEx] = useState(null)
  const [works, setWorks] = useState([])
  const [blocks, setBlocks] = useState(null) // 관람 순서대로 작품·글·구분선
  const [gb, setGb] = useState({ total: 0, items: [] })
  const [liked, setLiked] = useState(false)
  const [likeCount, setLikeCount] = useState(null) // null = 작가가 좋아요 수를 숨김
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(true)
  const [live, setLive] = useState(null) // 지금 관람 중인 사람 수
  const [leaving, setLeaving] = useState(false)
  const [fo, setFo] = useState({ me: false, following: false, exCount: null, followers: null })
  const [others, setOthers] = useState([])
  const [gbText, setGbText] = useState('')

  useEffect(() => {
    setLoading(true)
    getExhibition(id)
      .then((e) => {
        if (e.status === 'scheduled' && !e.is_owner) { navigate(`/exhibitions/${id}/upcoming`, { replace: true }); return }
        setEx(e)
        setLiked(e.stats.is_liked)
        setLikeCount(e.stats.like_count)
      })
      .catch((err) => setError(err.message || '전시회를 찾을 수 없어요.'))
      .finally(() => setLoading(false))
    listArtworks(id).then((r) => setWorks(r.items)).catch(() => {})
    getBlocks(id).then((r) => setBlocks(r.items)).catch(() => {})
    listGuestbook(id, 1).then(setGb).catch(() => {})
  }, [id])

  const toggleLike = async () => {
    try {
      const r = liked ? await unlikeExhibition(id) : await likeExhibition(id)
      setLiked(r.is_liked)
      if (r.like_count != null) setLikeCount(r.like_count)
    } catch (err) {
      setError(err.message || '좋아요를 처리하지 못했어요.')
    }
  }

  const [toast, setToast] = useState('')
  const share = async () => {
    setToast((await copyShareLink(ex)) ? '링크가 복사됐어요!' : '링크를 복사하지 못했어요.')
    setTimeout(() => setToast(''), 2000)
  }

  // 작가를 내가 이웃으로 추가했는지
  const ownerId = ex ? ex.owner.id : null
  useEffect(() => {
    if (!ownerId) return
    getProfile(ownerId)
      .then((p) => setFo({ me: p.is_me, following: p.is_following, exCount: p.exhibition_count ?? null, followers: p.follower_count }))
      .catch(() => {})
    getAuthorExhibitions(ownerId, Number(id), 6).then((r) => setOthers(r.items)).catch(() => {})
  }, [ownerId])

  const toggleFollow = async () => {
    try {
      const r = fo.following ? await unfollow(ownerId) : await follow(ownerId)
      setFo((f) => ({ ...f, following: r.is_following }))
    } catch (err) {
      setError(err.message || '이웃 처리를 하지 못했어요.')
    }
  }

  const sendGuestbook = async () => {
    if (!gbText.trim()) return
    try {
      await addGuestbook(id, gbText.trim())
      setGbText('')
      listGuestbook(id, 1).then(setGb).catch(() => {})
    } catch (err) {
      setError(err.message || '방명록을 남기지 못했어요.')
    }
  }

  // 어두운 테마일 땐 아래 탭바도 어둡게
  const darkPage = !!ex && isDark(ex.design.background_color || THEME_BG[ex.design.theme] || '#ffffff')
  useEffect(() => {
    document.body.classList.toggle('dk-page', darkPage && !leaving)
    return () => document.body.classList.remove('dk-page')
  }, [darkPage, leaving])
  // 전시를 관람할 땐 아래 탭바를 숨겨서 깔끔하게 보여줘요
  useEffect(() => {
    document.body.classList.add('viewing')
    return () => document.body.classList.remove('viewing')
  }, [])

  // 지금 관람 중: 공개된 전시를 보는 동안 30초마다 신호를 보내요
  const exId = ex ? ex.id : null
  const published = ex ? ex.status === 'published' : false
  useEffect(() => {
    if (!exId || !published) return undefined
    let stop = false
    const beat = () => sendPresence(exId).then((r) => { if (!stop) setLive(r.live_viewer_count) }).catch(() => {})
    beat()
    const t = setInterval(beat, 30000)
    return () => { stop = true; clearInterval(t) }
  }, [exId, published])

  // 배경 음악: 전시에 곡이 있으면 관람 중 재생해요 (자동 재생이 막히면 재생 버튼을 눌러 주세요)
  const track = ex && ex.design ? toTrack(ex.design.music) : null
  const autoplay = Boolean(ex && ex.design && ex.design.music_autoplay)
  const { current, playing, muted, time, duration } = usePlayer()
  const mmss = (n) => `${String(Math.floor(n / 60)).padStart(2, '0')}:${String(Math.floor(n % 60)).padStart(2, '0')}`
  const trackId = track ? track.id : null
  useEffect(() => {
    if (!track) { player.pause(); return undefined }
    let off = () => {}
    // 작품/방명록에서 돌아왔을 때는 이미 재생 중인 곡을 처음부터 다시 틀지 않아요
    if (autoplay && !(player.playing && player.current && player.current.id === track.id)) {
      player.play(track)
      // 브라우저가 자동 재생을 막으면, 화면을 처음 누르는 순간 재생해요
      const go = () => { if (!player.playing) player.play(track); off() }
      off = () => ['click', 'touchend', 'keydown'].forEach((e) => window.removeEventListener(e, go))
      ;['click', 'touchend', 'keydown'].forEach((e) => window.addEventListener(e, go))
    }
    return () => { off() }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [trackId, autoplay])

  if (loading) {
    return (
      <div>
        <Header title="전시회" />
        <p className="empty">불러오는 중…</p>
      </div>
    )
  }

  if (!ex) {
    return (
      <div>
        <Header title="전시회" />
        <p className="empty">{error || '전시회를 찾을 수 없어요.'}</p>
      </div>
    )
  }

  // 전시관 꾸미기(테마·배경색·글꼴·레이아웃·표지 스타일)를 화면에 반영
  const d = ex.design
  const rawBg = d.background_color || THEME_BG[d.theme] || '#ffffff'
  const dark = isDark(rawBg)
  // 어두운 테마는 기본 검정 대신 깊은 갤러리 톤으로
  const bg = dark && rawBg.toLowerCase() === '#2b2a28'
    ? 'linear-gradient(180deg, #1c1917 0%, #11100e 100%)'
    : rawBg
  const accent = d.accent_color || '#8b6f55'
  const layout = 'wall' // 배치는 세로로 쭉 내려가는 하나로 통일
  const fontFamily = d.font === 'serif' ? "'Noto Serif KR', serif" : "'Noto Sans KR', sans-serif"
  const coverImg = ex.cover_image_url
    ? `linear-gradient(rgba(0,0,0,.25), rgba(0,0,0,.45)), url(${mediaUrl(ex.cover_image_url)}) center / cover`
    : FALLBACK
  const heroBg = d.cover_style === 'title_only' ? accent : coverImg
  const showTitle = d.cover_style !== 'image_full'

  // 어두운 전시에서 나갈 땐 서서히 어두움이 걷힌 뒤 이동해요
  const goBack = () => {
    if (!dark) return navigate(-1)
    setLeaving(true)
    return setTimeout(() => navigate(-1), 380)
  }
  const listStyle =
    layout === 'grid'
      ? { display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 14, padding: '0 20px' }
      : layout === 'slide'
        ? { display: 'flex', gap: 16, overflowX: 'auto', scrollSnapType: 'x mandatory', padding: '0 20px' }
        : undefined

  return (
    <div
      className={dark ? 'dk dk-enter' : isMid(rawBg) ? 'mid' : ''}
      style={{
        background: bg,
        fontFamily,
        minHeight: '100vh',
        paddingBottom: 30,
        opacity: leaving ? 0 : 1,
        transition: 'opacity .38s ease',
      }}
    >
      {entered && <div className="enter-curtain" />}
      {toast && <div className="toast">{toast}</div>}
      <Header
        onBack={goBack}
        title={
          <span style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', lineHeight: 1.25 }}>
            <span>{ex.title || '제목 없는 전시'}</span>
            <span style={{ fontSize: 11, fontWeight: 400, opacity: 0.65 }}>{ex.owner.nickname}</span>
          </span>
        }
        right={
          ex.is_owner ? (
            <button className="draft-btn" style={{ color: 'inherit', fontSize: 14 }} onClick={() => navigate(`/exhibitions/${ex.id}/manage`)}>수정</button>
          ) : null
        }
      />

      <div className="hero" style={{ background: heroBg }}>
        <div className="hero-tags">
          <span className="hero-tag">{ex.status === 'published' ? CATEGORY[ex.category] || '공개' : '임시저장'}</span>
          {live != null && live > 0 && <span className="hero-tag hero-live"><i />지금 {live}명 관람 중</span>}
        </div>
        {showTitle && (
          <>
            <h1 className="hero-title">{ex.title || '제목 없는 전시'}</h1>
            {ex.subtitle && <div className="hero-date">{ex.subtitle}</div>}
            <div className="hero-date">
              {ex.start_date ? `${dot(ex.start_date)} ~ ${dot(ex.end_date)}` : ''}
            </div>
          </>
        )}
      </div>

      <div className="author-row" onClick={() => navigate(`/profile/${ex.owner.id}`)}>
        <div className="avatar small" />
        <div className="author-info">
          <div className="author-name">{ex.owner.nickname}</div>
          <div className="ex-meta">{fo.exCount != null ? `전시회 ${fo.exCount} · 이웃 ${(fo.followers ?? 0).toLocaleString()}` : `작품 ${works.length}`}</div>
        </div>
        {!fo.me && (
          <button
            className="nb-btn add"
            style={fo.following ? { background: '#efe5db', color: '#8b6f55' } : undefined}
            onClick={(e) => { e.stopPropagation(); toggleFollow() }}
          >
            {fo.following ? '✓ 이웃 중' : '+ 이웃'}
          </button>
        )}
      </div>

      <div className="ex-meta" style={{ display: 'flex', gap: 16, padding: '0 20px 12px' }}>
        {likeCount != null && <span>♡ {likeCount.toLocaleString()}</span>}
        <span>💬 {ex.stats.guestbook_count.toLocaleString()}</span>
        <span>👁 {ex.stats.view_count.toLocaleString()}</span>
      </div>

      {ex.description && (
        <blockquote className="intro" style={{ borderColor: accent }}>
          {ex.description}
        </blockquote>
      )}

      <div className="work-list" style={listStyle}>
        {works.length === 0 && <p className="empty">아직 작품이 없어요.</p>}
        {(blocks
          ? blocks.map((b) => (b.type === 'artwork' ? { ...b, work: works.find((w) => w.id === b.artwork.id) } : b))
          : works.map((w, i) => ({ id: w.id, type: 'artwork', artwork: { number: i + 1 }, work: w }))
        ).map((b) => {
          if (b.type === 'text') {
            return (
              <div key={`t${b.id}`} className={`blk blk-${b.text.style}`} style={{ textAlign: b.text.align === 'center' ? 'center' : 'left', borderColor: accent }}>
                <Markdown text={b.text.content} />
              </div>
            )
          }
          if (b.type === 'divider') {
            return b.divider.style === 'space' ? <div key={`d${b.id}`} style={{ height: 36 }} /> : <hr key={`d${b.id}`} className="blk-line" />
          }
          if (!b.work) return null
          return (
            <WorkItem
              key={b.work.id}
              work={b.work}
              index={(b.artwork.number || 1) - 1}
              layout={layout}
              accent={accent}
              onOpen={() => navigate(`/artworks/${b.work.id}/view`)}
            />
          )
        })}
      </div>

      {error && <div className="field-err">{error}</div>}

      {works.length > 0 && (
        <div className="ex-meta" style={{ textAlign: 'center', padding: '28px 0 0' }}>— 전시는 여기까지예요 —</div>
      )}

      <div className="action-row">
        <button className={liked ? 'btn-like on' : 'btn-like'} onClick={toggleLike}>
          {liked ? '♥' : '♡'} 좋아요{likeCount != null ? ` ${likeCount.toLocaleString()}` : ''}
        </button>
        <button className="btn-share" onClick={share}>공유하기</button>
      </div>

      <div className="guestbook">
        <div className="guestbook-head" style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'baseline' }}>
          <span>방명록 {gb.total}</span>
          <span className="ex-meta" style={{ cursor: 'pointer' }} onClick={() => navigate(`/exhibitions/${ex.id}/guestbook`)}>전체 보기</span>
        </div>
        <div className="gb-write" style={{ marginBottom: 12 }}>
          <input
            placeholder="방명록을 남겨주세요..."
            value={gbText}
            onChange={(e) => setGbText(e.target.value)}
            onKeyDown={(e) => e.key === 'Enter' && !e.nativeEvent.isComposing && sendGuestbook()}
          />
          <button onClick={sendGuestbook} aria-label="등록" disabled={!gbText.trim()}>
            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="#8b6f55" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round"><path d="M4 20l4-1 11-11a2.100 2.100 0 0 0-3-3L5 16z" /></svg>
          </button>
        </div>
        {gb.items.map((c) => (
          <div className="comment" key={c.id}>
            <div className="comment-top">
              <div className="avatar tiny" />
              <span className="comment-name">{c.author.nickname}</span>
              <span className="ex-meta">{ago(c.created_at)}</span>
            </div>
            <p className="comment-text">{c.content}</p>
            <div className="ex-meta">♡ {c.like_count ?? 0}</div>
          </div>
        ))}
      </div>

      {track && (
        <div className="ex-meta" style={{ textAlign: 'center', padding: '8px 20px', opacity: 0.7 }}>
          ♪ {track.title} — {track.artist} ·{' '}
          <a href={track.licenseUrl} target="_blank" rel="noreferrer" style={{ color: 'inherit' }}>{track.license}</a> · 음악 제공 Jamendo
        </div>
      )}

      {others.length > 0 && (
        <div style={{ padding: '24px 20px 12px' }}>
          <div className="guestbook-head" style={{ marginBottom: 12 }}>{ex.owner.nickname}의 다른 전시회</div>
          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 12 }}>
            {others.map((o) => (
              <div key={o.id} onClick={() => navigate(`/exhibitions/${o.id}`)} style={{ cursor: 'pointer' }}>
                <div
                  style={{ height: 110, borderRadius: 10, background: o.cover_image_url ? `url(${mediaUrl(o.cover_image_url)}) center / cover` : FALLBACK }}
                />
                <div className="ex-title small" style={{ marginTop: 6 }}>{o.title || '제목 없는 전시'}</div>
                {o.like_count != null && <div className="ex-meta">♡ {o.like_count.toLocaleString()}</div>}
              </div>
            ))}
          </div>
        </div>
      )}

      {track && (
        <div className={`mini-player${isPreview && ex.is_owner ? ' above' : ''}`}>
          <button className="mp-play" onClick={() => player.toggle(track)} aria-label="재생/일시정지">
            {playing && current && current.id === track.id ? '❚❚' : '▶'}
          </button>
          <div className="mp-text">
            <span className={`mq${(track.title + track.artist).length > 18 ? ' run' : ''}`}><em>{track.title} · {track.artist}</em></span>
            <small>{mmss(time)}{duration ? ` / ${mmss(duration)}` : ''}</small>
          </div>
          <div className="mp-track"><i style={{ width: duration ? `${Math.min(100, (time / duration) * 100)}%` : 0 }} /></div>
          <button className="mp-vol" onClick={() => player.toggleMute()} aria-label="소리 끄기/켜기">{muted ? '🔇' : '🔊'}</button>
        </div>
      )}

      {isPreview && ex.is_owner && <div style={{ height: 70 }} />}
      {isPreview && ex.is_owner && (
        <div className="bottom-bar" style={{ zIndex: 20, background: 'rgba(255,255,255,.92)' }}>
          <button className="btn secondary" style={{ flex: 1 }} onClick={() => navigate(`/exhibitions/${ex.id}/artworks`)}>계속 수정</button>
          <button className="btn primary" style={{ flex: 1.4 }} onClick={() => navigate('/publish')}>공개 설정으로</button>
        </div>
      )}
    </div>
  )
}

export default ExhibitionDetail
