import { useSyncExternalStore } from 'react'

// 앱 전체에서 하나만 쓰는 음악 플레이어
let audio = null
let current = null
let version = 0
const listeners = new Set()
// 전시 관람 화면, 작품 보기, 방명록에서는 음악을 이어서 틀고 그 밖의 화면으로 나가면 꺼요
// 꾸미기(/decorate)는 음악 미리듣기 때문에 넣어요 (화면을 나갈 때는 꾸미기 화면이 직접 꺼요)
const KEEP = /^\/(exhibitions\/\d+(\/guestbook|\/enter)?|artworks\/\d+\/view|decorate)\/?$/
let guard = null
const watch = () => {
  if (guard || typeof window === 'undefined') return
  guard = setInterval(() => {
    if (!audio || audio.paused) { clearInterval(guard); guard = null; return }
    if (!KEEP.test(window.location.pathname)) audio.pause()
  }, 400)
}
const emit = () => {
  version += 1
  listeners.forEach((f) => f())
}

// 처음 쓸 때 만들어요 (서버 렌더링/테스트에는 Audio가 없어서)
function getAudio() {
  if (!audio && typeof Audio !== 'undefined') {
    audio = new Audio()
    audio.loop = true
    audio.preload = 'none'
    audio.addEventListener('play', () => { watch(); emit() })
    audio.addEventListener('pause', emit)
    audio.addEventListener('timeupdate', emit)
    audio.addEventListener('loadedmetadata', emit)
  }
  return audio
}

export const player = {
  play(track) {
    const a = getAudio()
    if (!a || !track) return Promise.resolve()
    if (!current || current.id !== track.id) {
      a.src = track.audio
      current = track
    }
    // 브라우저 정책상 사용자가 화면을 누른 뒤에만 재생돼요 (실패해도 조용히 무시)
    return a.play().catch(() => {}).then(emit)
  },
  pause() {
    if (audio) audio.pause()
  },
  toggle(track) {
    if (audio && !audio.paused && current && (!track || current.id === track.id)) audio.pause()
    else player.play(track || current)
  },
  toggleMute() { if (audio) { audio.muted = !audio.muted; emit() } },
  get muted() { return Boolean(audio) && audio.muted },
  get time() { return audio ? audio.currentTime || 0 : 0 },
  get duration() { return audio && isFinite(audio.duration) ? audio.duration : 0 },
  get current() { return current },
  get playing() { return Boolean(audio) && !audio.paused },
  subscribe(fn) {
    listeners.add(fn)
    return () => listeners.delete(fn)
  },
}

// 컴포넌트에서 "지금 재생 중인지/어떤 곡인지"를 읽을 때 써요
export function usePlayer() {
  useSyncExternalStore(player.subscribe, () => version, () => version)
  return { current: player.current, playing: player.playing, muted: player.muted, time: player.time, duration: player.duration }
}
