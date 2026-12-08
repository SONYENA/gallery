// 카카오맵 SDK를 한 번만 불러오는 도우미
const KEY = import.meta.env.VITE_KAKAO_MAP_KEY
let loading = null

export function loadKakao() {
  if (!KEY) return Promise.reject(new Error('NO_KEY'))
  if (window.kakao?.maps?.services) return Promise.resolve(window.kakao)
  if (loading) return loading

  loading = new Promise((resolve, reject) => {
    const s = document.createElement('script')
    s.src = `https://dapi.kakao.com/v2/maps/sdk.js?appkey=${KEY}&libraries=services&autoload=false`
    s.onload = () => window.kakao.maps.load(() => resolve(window.kakao))
    s.onerror = () => {
      loading = null
      reject(new Error('LOAD_FAIL'))
    }
    document.head.appendChild(s)
  })
  return loading
}
