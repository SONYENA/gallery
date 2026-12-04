// 한국 시간 기준 날짜 도우미 (오픈 예약 D-day 표시용)
const ymd = (d) => new Date(d).toLocaleDateString('sv-SE', { timeZone: 'Asia/Seoul' }) // 2026-12-20
export const ddayOf = (iso) => {
  const a = Date.parse(ymd(iso)), b = Date.parse(ymd(Date.now()))
  return Math.max(0, Math.round((a - b) / 86400000))
}
export const openLabel = (iso) => {
  const d = new Date(iso)
  const date = d.toLocaleDateString('ko-KR', { timeZone: 'Asia/Seoul', year: 'numeric', month: '2-digit', day: '2-digit', weekday: 'short' })
    .replace(/\.\s*/g, '.').replace(/\.\(/, ' (') // 2026.12.20 (일)
  const time = d.toLocaleTimeString('ko-KR', { timeZone: 'Asia/Seoul', hour: 'numeric', minute: '2-digit', hour12: true })
  return `${date} ${time} 오픈`
}
export const todayKST = () => ymd(Date.now())
export const tomorrowKST = () => ymd(Date.now() + 86400000)
