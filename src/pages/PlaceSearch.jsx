import { useEffect, useRef, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import NavBar from '../components/NavBar'
import Button from '../components/Button'
import Icon from '../components/Icon'
import { places } from '../mocks/data'
import { loadKakao } from '../lib/kakao'

const Pin = ({ size = 18 }) => (
  <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="#8b6f55" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round">
    <path d="M12 21s-7-6.2-7-11.5a7 7 0 0 1 14 0C19 14.8 12 21 12 21z" /><circle cx="12" cy="9.5" r="2.5" />
  </svg>
)

// C2-2 장소 검색 (카카오 장소 검색 + 지도, 키가 없으면 예시 데이터)
function PlaceSearch() {
  const navigate = useNavigate()
  const [q, setQ] = useState('')
  const [results, setResults] = useState([])
  const [current, setCurrent] = useState(null)
  const [picked, setPicked] = useState(false) // 장소를 골랐으면 목록은 접고 지도를 바로 보여줘요
  const [msg, setMsg] = useState('')
  const mapEl = useRef(null)
  const mapObj = useRef(null)
  const marker = useRef(null)

  // 1) 검색어가 바뀌면 0.3초 뒤에 검색
  useEffect(() => {
    const keyword = q.trim()
    if (!keyword) {
      setResults([])
      setMsg('')
      return
    }
    let cancelled = false
    const timer = setTimeout(async () => {
      try {
        const kakao = await loadKakao()
        if (cancelled) return
        const ps = new kakao.maps.services.Places()
        ps.keywordSearch(keyword, (data, status) => {
          if (cancelled) return
          if (status === kakao.maps.services.Status.OK) {
            setResults(
              data.map((d) => ({
                id: d.id,
                name: d.place_name,
                address: d.road_address_name || d.address_name,
                roadAddress: d.road_address_name || '',
                jibunAddress: d.address_name || '',
                mapUrl: d.place_url || null,
                lat: Number(d.y),
                lng: Number(d.x),
              })),
            )
            setMsg('')
          } else if (status === kakao.maps.services.Status.ZERO_RESULT) {
            setResults([])
            setMsg('검색 결과가 없어요.')
          } else {
            setResults([])
            setMsg('검색 중 문제가 생겼어요. 잠시 후 다시 시도해 주세요.')
          }
        })
      } catch (e) {
        if (cancelled) return
        // 키가 없거나 SDK를 못 불러오면 예시 데이터로 대신 보여줘요
        setResults(places.filter((p) => p.name.includes(keyword)))
        setMsg(
          e.message === 'NO_KEY'
            ? '카카오 키가 없어서 예시 데이터로 보여주고 있어요.'
            : '카카오 지도를 불러오지 못했어요. (키/도메인 설정을 확인해 주세요)',
        )
      }
    }, 300)
    return () => {
      cancelled = true
      clearTimeout(timer)
    }
  }, [q])

  // 2) 선택한 장소가 바뀌면 지도에 표시
  useEffect(() => {
    if (!current || current.lat == null) return
    loadKakao()
      .then((kakao) => {
        const pos = new kakao.maps.LatLng(current.lat, current.lng)
        if (!mapObj.current) {
          mapObj.current = new kakao.maps.Map(mapEl.current, { center: pos, level: 3 })
        } else {
          mapObj.current.relayout() // 목록이 접히며 지도 크기가 바뀌어서 다시 맞춰요
          mapObj.current.setCenter(pos)
        }
        if (!marker.current) {
          marker.current = new kakao.maps.Marker({ position: pos, map: mapObj.current })
        } else {
          marker.current.setPosition(pos)
        }
      })
      .catch(() => {})
  }, [current])

  const confirm = () => {
    console.log('선택한 장소:', current)
    // 전시 만들기 임시 저장에 장소를 넣고 돌아가요
    try {
      const draft = JSON.parse(sessionStorage.getItem('exDraft') || '{}')
      sessionStorage.setItem(
        'exDraft',
        JSON.stringify({
          ...draft,
          place: current.name,
          placeAddress: current.address,
          placeLat: current.lat ?? null,
          placeLng: current.lng ?? null,
          placeId: current.id ?? null,
          placeRoad: current.roadAddress ?? current.address ?? '',
          placeJibun: current.jibunAddress ?? '',
          placeMapUrl: current.mapUrl ?? null,
        }),
      )
    } catch { /* 무시 */ }
    navigate(-1)
  }

  const hasCoords = current && current.lat != null

  return (
    <div className="app no-tab place">
      <NavBar title="장소 검색" />
      <div className="pl-body">
        <div className="pl-search">
          <Icon name="search" size={18} />
          <input value={q} onChange={(e) => { setQ(e.target.value); setPicked(false) }} placeholder="장소를 검색하세요 (예: 갤러리 가나)" />
          {q && (
            <button className="pl-clear" onClick={() => { setQ(''); setPicked(false) }} aria-label="지우기">✕</button>
          )}
        </div>

        {!picked && results.length > 0 && (
          <div className="pl-results">
            {results.map((p) => (
              <button
                key={p.id}
                className={current?.id === p.id ? 'pl-item on' : 'pl-item'}
                onClick={() => { setCurrent(p); setPicked(true) }}
              >
                <Pin />
                <span className="pl-text">
                  <b>{p.name}</b>
                  <span>{p.address}</span>
                </span>
                {current?.id === p.id && (
                  <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="#8a7b6e" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round"><polyline points="4 12 10 18 20 6" /></svg>
                )}
              </button>
            ))}
          </div>
        )}
        {/* 지도를 못 불러와 예시 데이터를 쓰는 중이면 장소를 고른 뒤에도 알려줘요 */}
        {msg && (!picked || !hasCoords) && <p className="pl-msg">{msg}</p>}

        <div className="pl-map">
          <div ref={mapEl} className="pl-map-canvas" />
          {!hasCoords && (
            <div className="pl-map-empty">
              <svg width="36" height="36" viewBox="0 0 24 24" fill="#8b6f55"><path d="M12 22s-7.5-6.5-7.5-12a7.5 7.5 0 0 1 15 0C19.5 15.5 12 22 12 22z" /><circle cx="12" cy="10" r="2.8" fill="#efe7de" /></svg>
              <span>지도에서 위치를 확인해 주세요</span>
            </div>
          )}
        </div>

        <div className="pl-selected">
          <span>선택한 장소</span>
          <b>{current ? `${current.name} · ${current.address}` : '선택된 장소가 없어요'}</b>
          {picked && results.length > 1 && (
            <button type="button" className="pl-again" onClick={() => setPicked(false)}>다른 장소 고르기</button>
          )}
        </div>

        <div className="up-fill" />
        <Button onClick={confirm} disabled={!current}>이 장소로 설정</Button>
      </div>
    </div>
  )
}

export default PlaceSearch
