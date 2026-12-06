import { useEffect, useRef, useState } from 'react'
import { useNavigate, useParams } from 'react-router-dom'
import Icon from '../components/Icon'
import UpcomingBody from '../components/UpcomingBody'
import { getExhibition, toTrack, mediaUrl, CATEGORY } from '../api'
import { openLabel } from '../lib/kst'
import { player, usePlayer } from '../lib/player'

// 전시 입장 연출
// - 열린 전시(E1 → E2): 어두운 방의 포스터 → 「입장하기」나 스크롤 → 어둠이 서서히 걷히며 작가가 꾸민 전시 화면이 나타나요.
//   작품 조명(E2)은 전시 화면에서 스포트라이트를 켠 작품에 켜져요.
// - 오픈 예정 전시: 작품 자리는 잠겨 있고, 끝에서 밝아지며 오픈 예고(E3) 화면이 나와요
const LOCKED = [
  'linear-gradient(180deg,#f5d180,#736b33)',
  'linear-gradient(180deg,#f2b280,#80594d)',
  'linear-gradient(180deg,#b2c7d9,#4d6680)',
]

const dot = (d) => (d ? d.replace(/-/g, '.') : '')

function Enter() {
  const { id } = useParams()
  const navigate = useNavigate()
  const [ex, setEx] = useState(null)
  const [works, setWorks] = useState([])
  const [error, setError] = useState('')

  useEffect(() => {
    getExhibition(id)
      .then((e) => {
        setEx(e)
        if (e.status === 'scheduled') {
          // 오픈 전에는 작품을 볼 수 없어서, 작품 수만큼 잠긴 자리를 보여줘요
          const n = Math.min(e.artwork_count || 0, 5)
          setWorks(Array.from({ length: n }, (_, i) => ({ id: i + 1, locked: true })))
        }
      })
      .catch((err) => setError(err.message || '전시회를 찾을 수 없어요.'))
  }, [id])

  const galleryRef = useRef(null)
  const finaleRef = useRef(null)
  const enteringRef = useRef(false)
  const [lit, setLit] = useState(0)        // 지금 조명이 켜진 작품 번호
  const [bright, setBright] = useState(0)  // 0(어두움) ~ 1(밝음)
  const [started, setStarted] = useState(false)
  const [entering, setEntering] = useState(false) // 입장하기를 눌러 전시 화면으로 넘어가는 중

  // 배경 음악: 작가가 전시에 고른 곡 (없으면 음악 버튼이 안 보여요)
  const track = ex && ex.design ? toTrack(ex.design.music) : null
  const { playing } = usePlayer()

  // 브라우저는 사용자가 화면을 한 번 눌러야 소리를 틀어 줘요
  useEffect(() => {
    if (!track || !ex.design.music_autoplay) return undefined
    const start = () => player.play(track)
    window.addEventListener('pointerdown', start, { once: true })
    return () => window.removeEventListener('pointerdown', start)
  }, [track, ex])

  // 화면을 나가면 음악 멈춤. 전시 화면으로 이어서 들어갈 때는 계속 틀어요 (player의 KEEP 목록이 관리)

  useEffect(() => {
    const onScroll = () => {
      const vh = window.innerHeight

      // 화면 가운데에 가장 가까운 작품에 조명
      const items = galleryRef.current?.querySelectorAll('.enter-work') || []
      let best = 0
      let bestDist = Infinity
      items.forEach((el, i) => {
        const r = el.getBoundingClientRect()
        const d = Math.abs(r.top + r.height / 2 - vh * 0.45)
        if (d < bestDist) { bestDist = d; best = i }
      })
      setLit(best)

      // 마지막 장면이 올라올수록 밝아짐
      const f = finaleRef.current?.getBoundingClientRect()
      if (f) {
        const p = (vh * 0.9 - f.top) / (vh * 0.6)
        setBright(Math.min(1, Math.max(0, p)))
      }
      setStarted(window.scrollY > 40)
    }
    onScroll()
    window.addEventListener('scroll', onScroll, { passive: true })
    window.addEventListener('resize', onScroll)
    return () => {
      window.removeEventListener('scroll', onScroll)
      window.removeEventListener('resize', onScroll)
    }
  }, [])

  const open = Boolean(ex) && ex.status !== 'scheduled'

  // 열린 전시: 포스터가 어둠 속으로 사라진 뒤 전시 화면으로 (전시 화면이 어둠을 걷어내며 시작해요)
  // 뒤로 가기를 누르면 소개 화면으로 돌아가게 입장 화면은 기록에서 빼요
  const goIn = () => {
    if (!open) {
      galleryRef.current?.scrollIntoView({ behavior: 'smooth', block: 'start' })
      return
    }
    if (enteringRef.current) return // 스크롤이 여러 번 들어와도 한 번만
    enteringRef.current = true
    setEntering(true)
    setTimeout(() => navigate(`/exhibitions/${id}?enter=1`, { replace: true }), 1200)
  }

  // 열린 전시는 포스터 한 장뿐이라 스크롤할 곳이 없어요. 아래로 스크롤하거나 쓸어올리면 입장해요.
  useEffect(() => {
    if (!open) return undefined
    let startY = null
    const onWheel = (e) => { if (e.deltaY > 20) goIn() }
    const onTouchStart = (e) => { startY = e.touches[0].clientY }
    const onTouchMove = (e) => { if (startY != null && startY - e.touches[0].clientY > 40) goIn() }
    window.addEventListener('wheel', onWheel, { passive: true })
    window.addEventListener('touchstart', onTouchStart, { passive: true })
    window.addEventListener('touchmove', onTouchMove, { passive: true })
    return () => {
      window.removeEventListener('wheel', onWheel)
      window.removeEventListener('touchstart', onTouchStart)
      window.removeEventListener('touchmove', onTouchMove)
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [open])

  const period = ex && ex.start_date ? `${dot(ex.start_date)} ~ ${dot(ex.end_date).slice(5)}` : ''

  if (!ex) return <div className="enter2"><p className="empty" style={{ color: '#fff', padding: 40, textAlign: 'center' }}>{error || '불러오는 중…'}</p></div>

  return (
    <div className={entering ? 'enter2 entering' : 'enter2'}>
      <div className="enter2-top" style={{ opacity: 1 - bright }}>
        <button className="enter-back" onClick={() => navigate(-1)} aria-label="뒤로">
          <Icon name="back" size={24} />
        </button>
        {track && (
          <button
            className="enter-music"
            onPointerDown={(e) => e.stopPropagation()}
            onClick={() => player.toggle(track)}
          >
            <span className={playing ? 'eq' : 'eq off'}><i /><i /><i /></span>
            {track.title}
          </button>
        )}
      </div>

      {/* 1. 포스터 */}
      <section className="enter2-intro">
        <div className="enter-glow" />
        <div className="enter-poster">
          <div style={{ background: ex.cover_image_url ? `url(${mediaUrl(ex.cover_image_url)}) center / cover` : 'linear-gradient(180deg, #8fa3c4, #2e4468)' }} />
        </div>
        <div className="enter-cat">{CATEGORY[ex.category] || '전시'}</div>
        <h1 className="enter-title">{ex.title || '제목 없는 전시'}</h1>
        <div className="enter-sub">{ex.owner.nickname}{ex.opening ? ` · ${openLabel(ex.opening.opens_at)}` : period ? ` · ${period}` : ''}</div>
        <div className="enter-fill" />
        <button className="enter-btn" onClick={goIn}>입장하기</button>
        <div className="enter-hint" style={{ opacity: started ? 0 : 1 }}>
          스크롤해서 입장 <Icon name="chev" size={12} className="rot90" />
        </div>
      </section>

      {!open && (
        <>
          {/* 2. 작품 자리 (스크롤하면 하나씩 조명이 켜짐, 오픈 전이라 잠겨 있어요) */}
          <section className="enter2-gallery" ref={galleryRef} style={{ opacity: 1 - bright * 0.9 }}>
            <div className="enter-beam" />
            {works.map((w, i) => (
              <div key={w.id} className={i === lit ? 'enter-work lit' : 'enter-work'}>
                <div className="enter-art" style={{ background: LOCKED[i % LOCKED.length], display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
                  <svg width="26" height="26" viewBox="0 0 24 24" fill="none" stroke="rgba(0,0,0,.55)" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round"><rect x="5" y="11" width="14" height="9" rx="2" /><path d="M8 11V8a4 4 0 0 1 8 0v3" /></svg>
                </div>
                <div className="enter-caption">
                  <span>{String(i + 1).padStart(2, '0')}</span>
                  <h2>작품 {i + 1}</h2>
                  <p>오픈하면 공개돼요</p>
                </div>
              </div>
            ))}
          </section>

          {/* 3. 밝아지면서 E3 화면 */}
          <section className="enter2-finale" ref={finaleRef} style={{ opacity: bright }}>
            <UpcomingBody ex={ex} />
          </section>
        </>
      )}
    </div>
  )
}

export default Enter
