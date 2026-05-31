import { NavLink, Outlet, useLocation, useNavigate } from 'react-router-dom'

import { useEffect, useMemo, useState } from 'react'

import {
  changeMyPasswordApi,
  confirmMyEmailChangeApi,
  requestMyEmailChangeApi,
  useAuth,
  type ChangePasswordPayload,
} from '../features/auth/auth'
import { getReviewQueueCount } from '../features/patients/api'

type NavigationItem = {
  to: string
  label: string
  end?: boolean
  permission?: string
}

const navigationItems: NavigationItem[] = [
  { to: '/', label: '工作台', end: true, permission: 'consultations.read' },
  { to: '/intake', label: '新建问诊', permission: 'consultations.read' },
  { to: '/risk-alerts', label: '风险分层', permission: 'consultations.read' },
  { to: '/rag', label: '临床依据', end: true, permission: 'rag.use' },
  { to: '/patients', label: '患者档案', permission: 'patients.read' },
  { to: '/review-queue', label: '待复核', permission: 'consultations.read' },
  { to: '/rag/library', label: '资料库', permission: 'rag.library.read' },
  { to: '/users', label: '用户管理', permission: 'users.manage' },
  { to: '/audit/logs', label: '审计日志', permission: 'users.manage' },
  { to: '/system-status', label: '系统支持' },
]

export function AppLayout() {
  const navigate = useNavigate()
  const location = useLocation()
  const { user, logout, can, isSubmitting, session } = useAuth()
  const [pendingReviewCount, setPendingReviewCount] = useState(0)
  const [showAccountPanel, setShowAccountPanel] = useState(false)
  const [accountTab, setAccountTab] = useState<'password' | 'email'>('password')
  const [passwordForm, setPasswordForm] = useState<ChangePasswordPayload>({ currentPassword: '', newPassword: '' })
  const [passwordSaving, setPasswordSaving] = useState(false)
  const [passwordError, setPasswordError] = useState('')
  const [passwordSuccess, setPasswordSuccess] = useState('')
  const [emailStep, setEmailStep] = useState<'input' | 'confirm'>('input')
  const [newEmail, setNewEmail] = useState('')
  const [emailRequestId, setEmailRequestId] = useState('')
  const [emailMaskedTarget, setEmailMaskedTarget] = useState('')
  const [emailCode, setEmailCode] = useState('')
  const [emailSaving, setEmailSaving] = useState(false)
  const [emailError, setEmailError] = useState('')
  const [emailSuccess, setEmailSuccess] = useState('')
  const canReadConsultations = can('consultations.read')
  const displayedPendingReviewCount = canReadConsultations ? pendingReviewCount : 0

  const visibleNavigationItems = useMemo(
    () => navigationItems.filter((item) => !item.permission || can(item.permission)),
    [can],
  )

  const currentSectionTitle = useMemo(() => {
    const matched = navigationItems.find((item) => item.to === location.pathname)
    return matched?.label ?? '工作台'
  }, [location.pathname])

  useEffect(() => {
    let cancelled = false

    if (!canReadConsultations) {
      return () => {
        cancelled = true
      }
    }

    void getReviewQueueCount('pending')
      .then((count) => {
        if (!cancelled) {
          setPendingReviewCount(count)
        }
      })
      .catch(() => {
        if (!cancelled) {
          setPendingReviewCount(0)
        }
      })

    return () => {
      cancelled = true
    }
  }, [canReadConsultations])

  async function handleLogout() {
    await logout()
    navigate('/login', { replace: true })
  }

  async function handleChangePassword(event: { preventDefault(): void }) {
    event.preventDefault()
    if (!session) return
    if (!passwordForm.currentPassword) {
      setPasswordError('请输入原密码')
      return
    }
    if (passwordForm.newPassword.length < 6) {
      setPasswordError('新密码长度不能少于 6 个字符')
      return
    }
    setPasswordSaving(true)
    setPasswordError('')
    setPasswordSuccess('')
    try {
      await changeMyPasswordApi(session.accessToken, passwordForm)
      setPasswordSuccess('密码已更新，下次登录请使用新密码。')
      setPasswordForm({ currentPassword: '', newPassword: '' })
      setTimeout(() => {
        setShowAccountPanel(false)
        setPasswordSuccess('')
      }, 2000)
    } catch (err) {
      setPasswordError(err instanceof Error ? err.message : '修改密码失败，请稍后重试。')
    } finally {
      setPasswordSaving(false)
    }
  }

  async function handleRequestEmailChange(event: { preventDefault(): void }) {
    event.preventDefault()
    if (!session) return
    if (!newEmail.trim()) {
      setEmailError('请输入新邮箱地址')
      return
    }
    setEmailSaving(true)
    setEmailError('')
    setEmailSuccess('')
    try {
      const result = await requestMyEmailChangeApi(session.accessToken, { newEmail: newEmail.trim() })
      setEmailRequestId(result.requestId)
      setEmailMaskedTarget(result.maskedTarget)
      setEmailStep('confirm')
      setEmailSuccess(result.message)
    } catch (err) {
      setEmailError(err instanceof Error ? err.message : '发送验证码失败，请稍后重试。')
    } finally {
      setEmailSaving(false)
    }
  }

  async function handleConfirmEmailChange(event: { preventDefault(): void }) {
    event.preventDefault()
    if (!session) return
    if (!emailCode.trim()) {
      setEmailError('请输入验证码')
      return
    }
    setEmailSaving(true)
    setEmailError('')
    setEmailSuccess('')
    try {
      await confirmMyEmailChangeApi(session.accessToken, { requestId: emailRequestId, verificationCode: emailCode.trim() })
      setEmailSuccess('邮箱已更新，请重新登录。')
      setTimeout(async () => {
        await logout()
        navigate('/login', { replace: true })
      }, 1500)
    } catch (err) {
      setEmailError(err instanceof Error ? err.message : '确认修改失败，请稍后重试。')
    } finally {
      setEmailSaving(false)
    }
  }

  return (
    <div className="shell-layout shell-layout--compressed">
      <aside className="shell-sidebar shell-sidebar--compressed">
        <div className="brand-block brand-block--compact">
          <span className="brand-badge brand-badge--neutral">慧诊</span>
          <h1>临床工作台</h1>
        </div>

        <nav className="nav-list" aria-label="Primary">
          {visibleNavigationItems.map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              end={item.end}
              className={({ isActive }) => (isActive ? 'nav-item nav-item--active' : 'nav-item')}
            >
              <span>{item.label}</span>
              {item.to === '/review-queue' && displayedPendingReviewCount > 0 ? <small>{displayedPendingReviewCount}</small> : null}
            </NavLink>
          ))}
        </nav>
      </aside>

      <div className="shell-main shell-main--compressed">
        <header className="topbar topbar--compressed">
          <div className="topbar__main topbar__main--compact">
            <span className="topbar__section-label">{currentSectionTitle}</span>
            <strong className="topbar__doctor-name">{user?.displayName ?? '工作台账号'}</strong>
            {user?.department ? <span className="topbar__doctor-meta">{user.department}</span> : null}
          </div>

          <div className="topbar__actions">
            <div className="topbar__stat topbar__stat--compact">
              <span>待复核</span>
              <strong>{displayedPendingReviewCount}</strong>
            </div>
            <button
              type="button"
              className="secondary-button"
              onClick={() => {
                setShowAccountPanel((v) => !v)
                setPasswordError('')
                setPasswordSuccess('')
                setEmailError('')
                setEmailSuccess('')
              }}
            >
              账号安全
            </button>
            <button type="button" className="secondary-button" onClick={handleLogout} disabled={isSubmitting}>
              {isSubmitting ? '退出中…' : '退出登录'}
            </button>
          </div>
        </header>

        {showAccountPanel ? (
          <section className="page-card">
            <div className="workspace-header workspace-header--tight">
              <div>
                <h2>账号安全</h2>
                <p className="page-card__description">当前邮箱：{user?.email || '未设置'}</p>
              </div>
              <button
                type="button"
                className="secondary-button"
                onClick={() => {
                  setShowAccountPanel(false)
                  setEmailStep('input')
                  setNewEmail('')
                  setEmailCode('')
                }}
              >
                收起
              </button>
            </div>
            <div className="workspace-tabs">
              <button type="button" className={accountTab === 'password' ? 'workspace-tab workspace-tab--active' : 'workspace-tab'} onClick={() => setAccountTab('password')}>修改密码</button>
              <button type="button" className={accountTab === 'email' ? 'workspace-tab workspace-tab--active' : 'workspace-tab'} onClick={() => setAccountTab('email')}>修改邮箱</button>
            </div>

            {accountTab === 'password' ? (
              <form className="login-form" onSubmit={handleChangePassword}>
                <label className="form-field form-field--full">
                  <span>原密码</span>
                  <input type="password" value={passwordForm.currentPassword} onChange={(e) => setPasswordForm((f) => ({ ...f, currentPassword: e.target.value }))} placeholder="请输入当前密码" maxLength={128} />
                </label>
                <label className="form-field form-field--full">
                  <span>新密码</span>
                  <input type="password" value={passwordForm.newPassword} onChange={(e) => setPasswordForm((f) => ({ ...f, newPassword: e.target.value }))} placeholder="请输入新密码（至少 6 个字符）" maxLength={128} />
                </label>
                {passwordError ? <p className="status-error">{passwordError}</p> : null}
                {passwordSuccess ? <p className="status-success">{passwordSuccess}</p> : null}
                <button type="submit" className="primary-button" disabled={passwordSaving}>{passwordSaving ? '更新中…' : '确认修改'}</button>
              </form>
            ) : null}

            {accountTab === 'email' ? (
              emailStep === 'input' ? (
                <form className="login-form" onSubmit={handleRequestEmailChange}>
                  <label className="form-field form-field--full">
                    <span>新邮箱</span>
                    <input type="email" value={newEmail} onChange={(e) => setNewEmail(e.target.value)} placeholder="请输入新邮箱地址" maxLength={120} autoComplete="email" />
                  </label>
                  {emailError ? <p className="status-error">{emailError}</p> : null}
                  {emailSuccess ? <p className="status-success">{emailSuccess}</p> : null}
                  <button type="submit" className="primary-button" disabled={emailSaving}>{emailSaving ? '发送中…' : '发送验证码'}</button>
                </form>
              ) : (
                <form className="login-form" onSubmit={handleConfirmEmailChange}>
                  <p className="page-card__description">验证码已发送至：{emailMaskedTarget}，请查收。</p>
                  <label className="form-field form-field--full">
                    <span>验证码</span>
                    <input type="text" value={emailCode} onChange={(e) => setEmailCode(e.target.value)} placeholder="请输入收到的验证码" maxLength={12} autoComplete="one-time-code" />
                  </label>
                  {emailError ? <p className="status-error">{emailError}</p> : null}
                  {emailSuccess ? <p className="status-success">{emailSuccess}</p> : null}
                  <div className="page-card__actions page-card__actions--inline">
                    <button type="submit" className="primary-button" disabled={emailSaving}>{emailSaving ? '确认中…' : '确认修改邮箱'}</button>
                    <button type="button" className="secondary-button" onClick={() => { setEmailStep('input'); setEmailCode(''); setEmailError(''); setEmailSuccess('') }}>重新发送</button>
                  </div>
                </form>
              )
            ) : null}
          </section>
        ) : null}

        <Outlet />
      </div>
    </div>
  )
}
