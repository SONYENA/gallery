import { useEffect, useState } from 'react'
import { useNavigate, useSearchParams } from 'react-router-dom'
import Icon from '../components/Icon'
import {
  searchAll, searchExhibitions, searchArtists, getRecentSearches, deleteRecentSearch,
  getSearchSuggestions, mediaUrl, tokens,
} from '../api'

// 서버에 아직 추천 검색어가 없을 때 대신 보여줘요
const DEFAULT_SUGGEST = ['여름', '바다', '필름', '도시', '일상']
const FALLBACK = 'linear-gradient(180deg, #e8ddd0, #c2aa92)'

// 06 검색: 검색어를 넣으면 전시 · 작가 · 태그 결과, 비어 있으면 최근/추천 검색어
function Search() {
  const navigate = useNavigate()
  const [params] = useSearchParams()
  const [q, setQ] = useState(params.get('q') || '')
  const [recent, setRecent] = useState([])
  const [suggest, setSuggest] = useState([])
  const [res, setRes] = useState(null) // { query, exhibitions, artists, tags }
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  useEffect(() => {
    getSearchSuggestions().then((r) => setSuggest(r.items.length ? r.items : DEFAULT_SUGGEST)).catch(() => setSuggest(DEFAULT_SUGGEST))
    if (tokens.access) getRecentSearches().then((r) => setRecent(r.items)).catch(() => {})
    const first = params.get('q')
    if (first) run(first)
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  const run = async (word) => {
    const text = word.trim()
    if (!text) return
    setQ(text)
    setBusy(true)
    setError('')
    try {
      setRes(await searchAll(text))
      if (tokens.access) getRecentSearches().then((r) => setRecent(r.items)).catch(() => {})
    } catch (e) {
      setError(e.message)
    } finally {
      setBusy(false)
    }
  }

  const removeRecent = async (word) => {
    setRecent(recent.filter((x) => x !== word))
    try { await deleteRecentSearch(word) } catch { /* 화면에서는 이미 지웠어요 */ }
  }
  const clearRecent = async () => {
    setRecent([])
    try { await deleteRecentSearch() } catch { /* 무시 */ }
  }

  // "더 보기": 다음 묶음을 불러와 뒤에 붙여요
  const more = async (kind) => {
    const cur = res[kind]
    const next = await (kind === 'exhibitions' ? searchExhibitions : searchArtists)(res.query, { offset: cur.items.length })
    setRes({ ...res, [kind]: { ...cur, items: [...cur.items, ...next.items] } })
  }

  const reset = () => { setQ(''); setRes(null); setError('') }
  const empty = res && res.exhibitions.total === 0 && res.artists.total === 0 && res.tags.total === 0

  return (
    <div className="app no-tab">
      <form className="search-bar" onSubmit={(e) => { e.preventDefault(); run(q) }}>
        <button type="button" className="navbar-btn" onClick={() => navigate('/')} aria-label="뒤로">
          <Icon name="back" size={22} />
        </button>
        <div className="search-input">
          <Icon name="search" size={18} />
          <input
            placeholder="전시, 작가, 태그 검색"
            value={q}
            onChange={(e) => { setQ(e.target.value); if (!e.target.value) setRes(null) }}
          />
        </div>
      </form>

      <div className="search-content">
        {busy && <p className="empty">찾는 중이에요…</p>}
        {error && <p className="empty">{error}</p>}

        {res && !busy && (
          <>
            {empty && <p className="empty">‘{res.query}’에 맞는 결과가 없어요.</p>}

            {res.tags.items.length > 0 && (
              <section className="search-section">
                <h3>태그</h3>
                <div className="chip-wrap">
                  {res.tags.items.map((t) => (
                    <button key={t.name} type="button" className="recent-chip sr-tag" onClick={() => run(`#${t.name}`)}>
                      <span>#{t.name}</span><em>{t.exhibition_count}</em>
                    </button>
                  ))}
                </div>
              </section>
            )}

            {res.exhibitions.items.length > 0 && (
              <section className="search-section">
                <h3>전시 <span className="sr-count">{res.exhibitions.total}</span></h3>
                <div className="popular-grid">
                  {res.exhibitions.items.map((ex) => (
                    <button key={ex.id} className="pop-card" onClick={() => navigate(`/exhibitions/${ex.id}/intro`)}>
                      <div className="pop-cover" style={{ background: ex.cover_image_url ? `url(${mediaUrl(ex.cover_image_url)}) center / cover` : FALLBACK }} />
                      <div className="pop-title">{ex.title || '제목 없는 전시'}</div>
                      <div className="pop-meta">
                        {ex.owner.nickname}
                        {ex.like_count != null && (<><Icon name="heart" size={14} />{ex.like_count.toLocaleString()}</>)}
                      </div>
                    </button>
                  ))}
                </div>
                {res.exhibitions.items.length < res.exhibitions.total && (
                  <button className="sr-more" onClick={() => more('exhibitions')}>전시 더 보기</button>
                )}
              </section>
            )}

            {res.artists.items.length > 0 && (
              <section className="search-section">
                <h3>작가 <span className="sr-count">{res.artists.total}</span></h3>
                {res.artists.items.map((a) => (
                  <button key={a.id} className="sr-artist" onClick={() => navigate(`/profile/${a.id}`)}>
                    <div className="sr-avatar" style={{ background: a.profile_image_url ? `url(${mediaUrl(a.profile_image_url)}) center / cover` : FALLBACK }} />
                    <div className="sr-info">
                      <b>{a.nickname}</b>
                      <span>{a.bio || `이웃 ${a.follower_count.toLocaleString()}명`}</span>
                    </div>
                  </button>
                ))}
                {res.artists.items.length < res.artists.total && (
                  <button className="sr-more" onClick={() => more('artists')}>작가 더 보기</button>
                )}
              </section>
            )}
          </>
        )}

        {!res && !busy && (
          <>
            <button className="ai-banner" onClick={() => navigate('/ai')}>
              <div className="ai-icon"><Icon name="spark" size={20} /></div>
              <div className="ai-btext">
                <b>AI 전시 추천</b>
                <span>AI가 취향에 맞는 전시를 추천해드려요</span>
              </div>
              <Icon name="chev" size={18} />
            </button>

            {recent.length > 0 && (
              <section className="search-section">
                <h3>최근 검색어 <button type="button" className="sr-clear" onClick={clearRecent}>전체 삭제</button></h3>
                <div className="chip-wrap">
                  {recent.map((r) => (
                    <span className="recent-chip" key={r}>
                      <button type="button" onClick={() => run(r)}>{r}</button>
                      <button type="button" aria-label={`${r} 삭제`} onClick={() => removeRecent(r)}>
                        <Icon name="close" size={12} />
                      </button>
                    </span>
                  ))}
                </div>
              </section>
            )}

            {suggest.length > 0 && (
              <section className="search-section list">
                <h3>추천 검색어</h3>
                {suggest.map((s) => (
                  <button key={s} className="suggest" onClick={() => run(s)}>
                    <Icon name="search" size={16} />
                    {s}
                  </button>
                ))}
              </section>
            )}
          </>
        )}
      </div>
    </div>
  )
}

export default Search
