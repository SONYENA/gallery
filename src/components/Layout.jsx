import { useEffect, useState } from 'react'
import { Outlet, NavLink, Navigate, useLocation } from 'react-router-dom'
import Icon from './Icon'
import { getUnreadCount, tokens } from '../api'

const TABS = [
  { to: '/home', icon: 'home' },
  { to: '/search', icon: 'search' },
  { to: '/exhibitions/new', icon: 'plus' },
  { to: '/alerts', icon: 'bell' },
  { to: '/', icon: 'user', end: true },
]

// 로그인 없이도 볼 수 있는 화면 (공유 링크로 들어온 관람객)
const PUBLIC = /^\/(exhibitions\/\d+|artworks\/\d+\/view)\/?$/

const FLOW = /^\/(exhibitions\/new|exhibitions\/\d+\/edit|decorate|places|publish)\/?$/

function Layout() {
  const [unread, setUnread] = useState(0)
  const { pathname } = useLocation()

  // 안 읽은 알림이 있으면 종 아이콘에 빨간 점 (화면을 옮길 때와 30초마다 확인)
  useEffect(() => {
    if (!tokens.access) return undefined
    const load = () => getUnreadCount().then((r) => setUnread(r.unread_count)).catch(() => {})
    load()
    const t = setInterval(load, 30000)
    return () => clearInterval(t)
  }, [pathname])

  // 로그인하지 않았으면 첫 화면(스플래시 → 로그인)으로
  if (!tokens.access && !PUBLIC.test(pathname)) return <Navigate to="/splash" replace />

  // 전시 만들기 단계(기본 정보 → 꾸미기 → 발행)에서는 탭바를 숨겨요. 잘못 눌러 흐름을 벗어나지 않게.
  if (FLOW.test(pathname)) {
    return (
      <div className="app no-tab flow">
        <Outlet />
      </div>
    )
  }

  return (
    <div className="app">
      <Outlet />
      <nav className="tabbar">
        {TABS.map((t) => (
          <NavLink key={t.to} to={t.to} end={t.end} state={t.icon === 'plus' ? { fresh: true } : undefined}>
            <Icon name={t.icon} />
            {t.icon === 'bell' && unread > 0 && <i className="tab-dot" />}
          </NavLink>
        ))}
      </nav>
    </div>
  )
}

export default Layout
