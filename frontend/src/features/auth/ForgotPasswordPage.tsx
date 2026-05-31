import { useState, type FormEvent } from 'react'
import { Link, Navigate } from 'react-router-dom'

import { clearStoredAuthSession, confirmPasswordResetApi, requestPasswordResetApi, useAuth } from './auth'

type ResetStep = 'request' | 'confirm' | 'done'

export function ForgotPasswordPage() {
  const { isAuthenticated } = useAuth()
  const [step, setStep] = useState<ResetStep>('request')
  const [identifier, setIdentifier] = useState('')
  const [requestId, setRequestId] = useState('')
  const [maskedTarget, setMaskedTarget] = useState('')
  const [inputCode, setInputCode] = useState('')
  const [newPassword, setNewPassword] = useState('')
  const [confirmPassword, setConfirmPassword] = useState('')
  const [isSubmitting, setIsSubmitting] = useState(false)
  const [error, setError] = useState('')
  const [success, setSuccess] = useState('')

  if (isAuthenticated) {
    return <Navigate to="/" replace />
  }

  async function handleRequestSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()

    const normalizedIdentifier = identifier.trim()
    if (!normalizedIdentifier) {
      setError('请输入账号绑定的QQ邮箱地址。')
      return
    }

    try {
      setIsSubmitting(true)
      setError('')
      setSuccess('')

      const result = await requestPasswordResetApi({ identifier: normalizedIdentifier })
      setRequestId(result.requestId)
      setMaskedTarget(result.maskedTarget)
      setInputCode('')
      setNewPassword('')
      setConfirmPassword('')
      setStep('confirm')
      setSuccess(result.message)
    } catch (err) {
      setError(err instanceof Error ? err.message : '获取验证码失败，请稍后重试。')
    } finally {
      setIsSubmitting(false)
    }
  }

  async function handleConfirmSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()

    const normalizedCode = inputCode.trim()
    if (!normalizedCode) {
      setError('请输入验证码后再设置新密码。')
      return
    }

    if (newPassword.length < 6) {
      setError('新密码长度不能少于 6 个字符。')
      return
    }

    if (confirmPassword !== newPassword) {
      setError('两次输入的新密码不一致，请重新确认。')
      return
    }

    try {
      setIsSubmitting(true)
      setError('')
      setSuccess('')

      const result = await confirmPasswordResetApi({
        requestId,
        verificationCode: normalizedCode,
        newPassword,
      })

      clearStoredAuthSession()
      setStep('done')
      setInputCode('')
      setNewPassword('')
      setConfirmPassword('')
      setSuccess(result.message)
    } catch (err) {
      setError(err instanceof Error ? err.message : '重置密码失败，请稍后重试。')
    } finally {
      setIsSubmitting(false)
    }
  }

  function handleRestart() {
    setStep('request')
    setRequestId('')
    setMaskedTarget('')
    setInputCode('')
    setNewPassword('')
    setConfirmPassword('')
    setError('')
    setSuccess('')
  }

  return (
    <div className="app-shell login-shell">
      <div className="login-container login-container--editorial">
        <section className="login-intro-card">
          <span className="brand-badge brand-badge--neutral">慧诊AI</span>
          <h2 className="dashboard-title">找回登录密码</h2>
          <p className="hero-copy">用于帮助医生或管理员通过已绑定QQ邮箱完成身份校验并重置密码。</p>
          <div className="summary-note summary-note--soft">
            <p>系统内容仅供临床辅助参考，请结合病史、查体与线下评估综合判断。</p>
            {step === 'request' ? <p>请输入账号绑定的QQ邮箱，系统将发送验证码至该邮箱。</p> : null}
            {step === 'confirm' ? (
              <p>
                验证码已发送至邮箱：{maskedTarget || '已绑定邮箱'}，请查收。
              </p>
            ) : null}
            {step === 'done' ? <p>密码已重置成功，请返回登录页使用新密码进入工作台。</p> : null}
          </div>
        </section>

        <section className="page-card login-card login-card--editorial">
          <h2>{step === 'request' ? '获取验证码' : step === 'confirm' ? '校验验证码并设置新密码' : '重置完成'}</h2>
          <p className="page-card__description">
            {step === 'request'
              ? '请输入账号标识后获取验证码。'
              : step === 'confirm'
                ? '请输入验证码，并设置新的登录密码。'
                : '现在可以返回登录页，使用新密码继续工作。'}
          </p>

          {error ? <p className="status-error">{error}</p> : null}
          {success ? <p className="status-success">{success}</p> : null}

          {step === 'request' ? (
            <form className="login-form" onSubmit={handleRequestSubmit}>
              <label className="form-field form-field--full">
                <span>账号绑定的QQ邮箱</span>
                <input
                  type="email"
                  value={identifier}
                  onChange={(event) => setIdentifier(event.target.value)}
                  placeholder="请输入账号绑定的QQ邮箱"
                  autoComplete="username"
                  maxLength={120}
                  disabled={isSubmitting}
                />
              </label>

              <button type="submit" className="primary-button" disabled={isSubmitting}>
                {isSubmitting ? '发送中…' : '获取验证码'}
              </button>
            </form>
          ) : null}

          {step === 'confirm' ? (
            <form className="login-form" onSubmit={handleConfirmSubmit}>
              <div className="summary-note summary-note--soft">
                <p>账号标识：{identifier.trim()}</p>
                <p>验证码已发送至邮箱：{maskedTarget || '已绑定邮箱'}，请查收。</p>
              </div>

              <label className="form-field form-field--full">
                <span>验证码</span>
                <input
                  type="text"
                  value={inputCode}
                  onChange={(event) => setInputCode(event.target.value)}
                  placeholder="请输入收到的验证码"
                  autoComplete="one-time-code"
                  maxLength={12}
                  disabled={isSubmitting}
                />
              </label>

              <label className="form-field form-field--full">
                <span>新密码</span>
                <input
                  type="password"
                  value={newPassword}
                  onChange={(event) => setNewPassword(event.target.value)}
                  placeholder="请输入新的登录密码"
                  autoComplete="new-password"
                  maxLength={128}
                  disabled={isSubmitting}
                />
              </label>

              <label className="form-field form-field--full">
                <span>确认新密码</span>
                <input
                  type="password"
                  value={confirmPassword}
                  onChange={(event) => setConfirmPassword(event.target.value)}
                  placeholder="请再次输入新密码"
                  autoComplete="new-password"
                  maxLength={128}
                  disabled={isSubmitting}
                />
              </label>

              <div className="page-card__actions page-card__actions--inline">
                <button type="submit" className="primary-button" disabled={isSubmitting || !requestId}>
                  {isSubmitting ? '提交中…' : '确认重置密码'}
                </button>
                <button type="button" className="secondary-button" onClick={handleRestart} disabled={isSubmitting}>
                  重新获取验证码
                </button>
              </div>
            </form>
          ) : null}

          {step === 'done' ? (
            <div className="page-stack page-stack--compact">
              <div className="summary-note summary-note--soft">
                <p>账号标识：{identifier.trim()}</p>
                <p>请尽快使用新密码重新登录，并妥善保管账号信息。</p>
              </div>
              <div className="page-card__actions page-card__actions--inline">
                <Link to="/login" className="primary-button page-link-button">
                  返回登录
                </Link>
                <button type="button" className="secondary-button" onClick={handleRestart}>
                  再次找回密码
                </button>
              </div>
            </div>
          ) : null}

          {step !== 'done' ? (
            <div className="page-card__actions page-card__actions--inline">
              <Link to="/login" className="secondary-button page-link-button">
                返回登录
              </Link>
            </div>
          ) : null}
        </section>
      </div>
    </div>
  )
}
