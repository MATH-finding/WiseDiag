import { useEffect, useState } from 'react'

import { API_BASE_URL } from '../../shared/config/api'
import { getJson } from '../../shared/lib/http'

type SystemHealth = {
  status: string
}

type LoadState = 'idle' | 'loading' | 'success' | 'error'

export function SystemStatusPage() {
  const [loadState, setLoadState] = useState<LoadState>('idle')
  const [health, setHealth] = useState<SystemHealth | null>(null)
  const [error, setError] = useState<string>('')

  useEffect(() => {
    let cancelled = false

    async function loadHealth() {
      try {
        setLoadState('loading')
        const data = await getJson<SystemHealth>(`${API_BASE_URL}/health`)

        if (!cancelled) {
          setHealth(data)
          setLoadState('success')
        }
      } catch (err) {
        if (!cancelled) {
          setError(err instanceof Error ? err.message : '系统状态检查失败')
          setLoadState('error')
        }
      }
    }

    loadHealth()

    return () => {
      cancelled = true
    }
  }, [])

  const serviceAddress = `${API_BASE_URL}/health`
  const currentStatus =
    loadState === 'loading'
      ? '正在检查'
      : loadState === 'success'
        ? `运行正常 · ${health?.status ?? 'ok'}`
        : loadState === 'error'
          ? '暂时无法确认'
          : '待检查'
  const currentAction =
    loadState === 'loading'
      ? '请稍候查看系统反馈'
      : loadState === 'success'
        ? '当前无需额外处理'
        : loadState === 'error'
          ? '请检查后端服务或网络连接'
          : '等待页面完成状态检查'

  return (
    <div className="page-stack page-stack--compact">
      <section className="hero-section">
        <div className="editorial-header">
          <span className="editorial-kicker">运行支持</span>
          <h2 className="dashboard-title">当前系统联通状态</h2>
          <p className="hero-copy">这里仅用于确认当前服务是否可用，便于快速判断是否需要处理环境或连接问题。</p>
        </div>
      </section>

      <section className="page-card page-card--status">
        <div className="workspace-header">
          <div>
            <h2>当前状态卡</h2>
            <p className="page-card__description">首屏只保留当前状态、服务地址与下一步处理建议。</p>
          </div>
        </div>

        <div className="summary-list summary-list--inline">
          <div>
            <span>当前状态</span>
            <strong>{currentStatus}</strong>
          </div>
          <div>
            <span>服务地址</span>
            <strong>{serviceAddress}</strong>
          </div>
          <div>
            <span>是否需要处理</span>
            <strong>{currentAction}</strong>
          </div>
        </div>

        {loadState === 'error' ? (
          <div className="summary-note summary-note--soft">
            <p>
              <strong>补充信息：</strong>
              {error}
            </p>
          </div>
        ) : null}
      </section>
    </div>
  )
}
