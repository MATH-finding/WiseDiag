import { useState, type FormEvent } from 'react'
import { Link, Navigate, useLocation, useNavigate } from 'react-router-dom'

import { useAuth } from './auth'

export function LoginPage() {
  const location = useLocation()
  const navigate = useNavigate()
  const { isAuthenticated, isBootstrapping, isSubmitting, login } = useAuth()
  const [identifier, setIdentifier] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState('')
  const redirectTarget = getRedirectTarget(location.state)

  if (isAuthenticated) {
    return <Navigate to={redirectTarget} replace />
  }

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()

    const normalizedIdentifier = identifier.trim()
    if (!normalizedIdentifier) {
      setError('请输入用户名或邮箱后再进入工作台。')
      return
    }

    if (!password.trim()) {
      setError('请输入密码后再进入工作台。')
      return
    }

    setError('')

    try {
      await login({
        identifier: normalizedIdentifier,
        password,
      })
      navigate(redirectTarget, { replace: true })
    } catch (err) {
      const msg = err instanceof Error ? err.message : ''
      if (msg.includes('body.') || msg.toLowerCase().includes('password') || msg.includes('characters')) {
        setError('账号或密码错误，请重新输入。')
      } else {
        setError(msg || '登录失败，请稍后重试。')
      }
    }
  }

  return (
    <div className="app-shell login-shell">
      <div className="login-container login-container--editorial">
        <section className="login-intro-card">
          <span className="brand-badge brand-badge--neutral">慧诊</span>
          <h2 className="dashboard-title">进入基层临床工作台</h2>
          <p className="hero-copy">
            用于辅助问诊、风险识别、患者管理、临床依据查询与医生复核。
          </p>
          <div className="summary-note summary-note--soft">
            <p>系统内容仅供临床辅助参考，请结合病史、查体与线下评估综合判断。</p>
            <p>{redirectTarget === '/' ? '登录后将进入工作台首页。' : '登录后将自动返回你刚才访问的页面。'}</p>
          </div>
        </section>

        <section className="page-card login-card login-card--editorial">
          <h2>登录</h2>
          <p className="page-card__description">请输入用户名或邮箱，以及密码。</p>

          <form className="login-form" onSubmit={handleSubmit}>
            <label className="form-field form-field--full">
              <span>用户名 / 邮箱</span>
              <input
                type="text"
                value={identifier}
                onChange={(event) => setIdentifier(event.target.value)}
                placeholder="请输入用户名或邮箱"
                autoComplete="username"
                maxLength={120}
                disabled={isBootstrapping || isSubmitting}
              />
            </label>

            <label className="form-field form-field--full">
              <span>密码</span>
              <input
                type="password"
                value={password}
                onChange={(event) => setPassword(event.target.value)}
                placeholder="请输入密码"
                autoComplete="current-password"
                maxLength={128}
                disabled={isBootstrapping || isSubmitting}
              />
            </label>

            {error ? <p className="status-error">{error}</p> : null}

            <button type="submit" className="primary-button" disabled={isBootstrapping || isSubmitting}>
              {isBootstrapping ? '初始化中…' : isSubmitting ? '登录中…' : '进入工作台'}
            </button>
          </form>

          <div className="page-card__actions page-card__actions--inline">
            <Link to="/forgot-password" className="secondary-button page-link-button" style={{ width: '100%' }}>
              忘记密码
            </Link>
          </div>
        </section>
      </div>
    </div>
  )
}

function getRedirectTarget(locationState: unknown): string {
  if (!locationState || typeof locationState !== 'object') {
    return '/'
  }

  const candidate = (locationState as { from?: unknown }).from
  if (typeof candidate !== 'string' || !candidate.startsWith('/') || candidate === '/login') {
    return '/'
  }

  return candidate
}
