import { Navigate, Outlet, useLocation } from 'react-router-dom'

import { useAuth } from './auth'

export function RequireAuth() {
  const { isAuthenticated, isBootstrapping } = useAuth()
  const location = useLocation()

  if (isBootstrapping) {
    return (
      <div className="app-shell login-shell">
        <section className="page-card login-card">
          <span className="page-card__badge">Auth</span>
          <h2>正在恢复登录状态</h2>
          <p className="page-card__description">正在校验账号会话与权限，请稍候。</p>
        </section>
      </div>
    )
  }

  if (!isAuthenticated) {
    const redirectTarget = `${location.pathname}${location.search}${location.hash}`
    return <Navigate to="/login" replace state={{ from: redirectTarget === '/login' ? '/' : redirectTarget }} />
  }

  return <Outlet />
}
