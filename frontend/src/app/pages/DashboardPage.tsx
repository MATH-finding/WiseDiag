import { Link } from 'react-router-dom'
import { useEffect, useMemo, useState } from 'react'

import { getSystemAnalytics, type SystemAnalytics } from '../api/system'

const fallbackAnalytics: SystemAnalytics = {
  daily_consultations: [],
  risk_distribution: { high: 0, medium: 0, low: 0 },
  review_throughput: { pending: 0, reviewed: 0, needs_followup: 0 },
  referral_rate: 0,
  top_chief_complaints: [],
  recent_consultations: [],
}

export function DashboardPage() {
  const [analytics, setAnalytics] = useState<SystemAnalytics>(fallbackAnalytics)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  useEffect(() => {
    let cancelled = false

    void getSystemAnalytics()
      .then((response) => {
        if (!cancelled) {
          setAnalytics(response)
          setError('')
        }
      })
      .catch((err: unknown) => {
        if (!cancelled) {
          setAnalytics(fallbackAnalytics)
          setError(err instanceof Error ? err.message : '无法加载统计数据。')
        }
      })
      .finally(() => {
        if (!cancelled) {
          setLoading(false)
        }
      })

    return () => {
      cancelled = true
    }
  }, [])

  const totalConsultations = useMemo(() => {
    const { high, medium, low } = analytics.risk_distribution
    return high + medium + low
  }, [analytics.risk_distribution])

  const recent7Days = useMemo(() => {
    return analytics.daily_consultations.slice(-7)
  }, [analytics.daily_consultations])

  const maxDailyCount = useMemo(() => {
    if (recent7Days.length === 0) return 1
    return Math.max(...recent7Days.map((d) => d.count), 1)
  }, [recent7Days])

  return (
    <div className="page-stack page-stack--compact">
      <section className="section-block section-block--compact">
        <div className="workspace-header workspace-header--tight">
          <div>
            <h2>工作台概览</h2>
            <p className="page-card__description">今日任务与平台运营数据总览。</p>
          </div>
        </div>

        {loading ? <p className="page-card__description">统计数据加载中…</p> : null}
        {error ? <p className="status-error">{error}</p> : null}

        <div className="dashboard-main-grid">
          <div className="dashboard-left-column">
            <div className="dashboard-metrics-row">
              <MetricCard
                label="待复核"
                value={analytics.review_throughput.pending}
                accent="warning"
                href="/review-queue"
              />
              <MetricCard
                label="已复核"
                value={analytics.review_throughput.reviewed}
                accent="success"
              />
              <MetricCard
                label="需随访"
                value={analytics.review_throughput.needs_followup}
                accent="followup"
              />
            </div>

            <div className="dashboard-chart-card">
              <div className="chart-header">
                <h3>近7天问诊量</h3>
              </div>
              <div className="line-chart-container">
                {recent7Days.length === 0 ? (
                  <div className="chart-empty">暂无数据</div>
                ) : (
                  <svg className="line-chart" viewBox="0 0 280 120" preserveAspectRatio="none">
                    <defs>
                      <linearGradient id="lineGradient" x1="0" y1="0" x2="0" y2="1">
                        <stop offset="0%" stopColor="rgba(59, 130, 246, 0.3)" />
                        <stop offset="100%" stopColor="rgba(59, 130, 246, 0.05)" />
                      </linearGradient>
                    </defs>
                    <polyline
                      fill="url(#lineGradient)"
                      stroke="none"
                      points={getAreaPoints(recent7Days, maxDailyCount)}
                    />
                    <polyline
                      fill="none"
                      stroke="#3b82f6"
                      strokeWidth="2"
                      points={getLinePoints(recent7Days, maxDailyCount)}
                    />
                    {recent7Days.map((d, i) => {
                      const x = (i / (recent7Days.length - 1 || 1)) * 280
                      const y = 120 - (d.count / maxDailyCount) * 100
                      return (
                        <circle
                          key={d.date}
                          cx={x}
                          cy={y}
                          r="3"
                          fill="#3b82f6"
                        />
                      )
                    })}
                  </svg>
                )}
                <div className="line-chart-labels">
                  {recent7Days.map((d) => (
                    <span key={d.date} className="chart-label">
                      {formatShortDate(d.date)}
                    </span>
                  ))}
                </div>
              </div>
            </div>

            <div className="dashboard-chart-row">
              <div className="dashboard-chart-card dashboard-chart-card--half">
                <div className="chart-header">
                  <h3>风险分布</h3>
                </div>
                <div className="bar-chart-container">
                  <div className="bar-chart-item">
                    <span className="bar-label">高</span>
                    <div className="bar-track">
                      <div
                        className="bar-fill bar-fill--high"
                        style={{
                          width: `${totalConsultations > 0 ? (analytics.risk_distribution.high / totalConsultations) * 100 : 0}%`,
                        }}
                      />
                    </div>
                    <span className="bar-value">{analytics.risk_distribution.high}</span>
                  </div>
                  <div className="bar-chart-item">
                    <span className="bar-label">中</span>
                    <div className="bar-track">
                      <div
                        className="bar-fill bar-fill--medium"
                        style={{
                          width: `${totalConsultations > 0 ? (analytics.risk_distribution.medium / totalConsultations) * 100 : 0}%`,
                        }}
                      />
                    </div>
                    <span className="bar-value">{analytics.risk_distribution.medium}</span>
                  </div>
                  <div className="bar-chart-item">
                    <span className="bar-label">低</span>
                    <div className="bar-track">
                      <div
                        className="bar-fill bar-fill--low"
                        style={{
                          width: `${totalConsultations > 0 ? (analytics.risk_distribution.low / totalConsultations) * 100 : 0}%`,
                        }}
                      />
                    </div>
                    <span className="bar-value">{analytics.risk_distribution.low}</span>
                  </div>
                </div>
              </div>

              <div className="dashboard-chart-card dashboard-chart-card--half">
                <div className="chart-header">
                  <h3>常见主诉 Top5</h3>
                </div>
                <div className="list-chart-container">
                  {analytics.top_chief_complaints.length === 0 ? (
                    <div className="chart-empty">暂无数据</div>
                  ) : (
                    analytics.top_chief_complaints.map((item, index) => (
                      <div key={item.complaint} className="list-chart-item">
                        <span className="list-chart-rank">{index + 1}</span>
                        <span className="list-chart-label" title={item.complaint}>
                          {truncate(item.complaint, 8)}
                        </span>
                        <span className="list-chart-value">{item.count}</span>
                      </div>
                    ))
                  )}
                </div>
              </div>
            </div>
          </div>

          <div className="dashboard-right-column">
            <div className="dashboard-chart-card">
              <div className="chart-header">
                <h3>审核进度</h3>
                <span className="chart-subtitle">
                  转诊率 {(analytics.referral_rate * 100).toFixed(1)}%
                </span>
              </div>
              <div className="progress-ring-container">
                <svg className="progress-ring" viewBox="0 0 120 120">
                  <circle
                    className="progress-ring-bg"
                    cx="60"
                    cy="60"
                    r="50"
                  />
                  <circle
                    className="progress-ring-fill progress-ring-fill--reviewed"
                    cx="60"
                    cy="60"
                    r="50"
                    strokeDasharray={`${getProgressCircumference(analytics.review_throughput.reviewed, totalConsultations)} 314`}
                  />
                  <circle
                    className="progress-ring-fill progress-ring-fill--pending"
                    cx="60"
                    cy="60"
                    r="50"
                    strokeDasharray={`${getProgressCircumference(analytics.review_throughput.pending, totalConsultations)} 314`}
                    strokeDashoffset={-getProgressCircumference(analytics.review_throughput.reviewed, totalConsultations)}
                  />
                </svg>
                <div className="progress-ring-center">
                  <strong>{totalConsultations}</strong>
                  <span>总问诊</span>
                </div>
              </div>
              <div className="progress-legend">
                <div className="legend-item">
                  <span className="legend-dot legend-dot--reviewed" />
                  <span>已复核 {analytics.review_throughput.reviewed}</span>
                </div>
                <div className="legend-item">
                  <span className="legend-dot legend-dot--pending" />
                  <span>待复核 {analytics.review_throughput.pending}</span>
                </div>
                <div className="legend-item">
                  <span className="legend-dot legend-dot--followup" />
                  <span>需随访 {analytics.review_throughput.needs_followup}</span>
                </div>
              </div>
            </div>

            <div className="dashboard-chart-card">
              <div className="chart-header">
                <h3>最近问诊</h3>
              </div>
              <div className="recent-list">
                {analytics.recent_consultations.length === 0 ? (
                  <div className="chart-empty">暂无数据</div>
                ) : (
                  analytics.recent_consultations.map((c) => (
                    <Link
                      key={c.id}
                      to={`/patients/${c.id.split('-')[0] ?? ''}/consultations`}
                      className="recent-item"
                    >
                      <div className="recent-item__header">
                        <strong>{c.patient_name}</strong>
                        <RiskBadge level={c.risk_level} />
                      </div>
                      <p className="recent-item__complaint">{truncate(c.chief_complaint, 20)}</p>
                      <time className="recent-item__time">{formatTime(c.created_at)}</time>
                    </Link>
                  ))
                )}
              </div>
            </div>
          </div>
        </div>

        <div className="page-card__actions page-card__actions--inline dashboard-actions">
          <Link to="/intake" className="primary-button page-link-button">
            新建问诊
          </Link>
          <Link to="/review-queue" className="secondary-button page-link-button">
            查看待复核
          </Link>
          <Link to="/patients" className="secondary-button page-link-button">
            查找患者
          </Link>
          <Link to="/rag" className="secondary-button page-link-button">
            查看临床依据
          </Link>
        </div>
      </section>
    </div>
  )
}

function MetricCard({
  label,
  value,
  accent,
  href,
}: {
  label: string
  value: number
  accent: 'warning' | 'success' | 'followup'
  href?: string
}) {
  const content = (
    <div className={`metric-card metric-card--${accent}`}>
      <strong>{value}</strong>
      <span>{label}</span>
    </div>
  )

  if (href) {
    return (
      <Link to={href} className="metric-card-link">
        {content}
      </Link>
    )
  }

  return content
}

function RiskBadge({ level }: { level: string }) {
  const isHigh = level.includes('高')
  const isMedium = level.includes('中')

  return (
    <span className={`risk-badge ${isHigh ? 'risk-badge--high' : isMedium ? 'risk-badge--medium' : 'risk-badge--low'}`}>
      {isHigh ? '高' : isMedium ? '中' : '低'}
    </span>
  )
}

function getLinePoints(data: { count: number }[], max: number): string {
  if (data.length === 0) return ''
  if (data.length === 1) return '0,60 280,60'

  return data
    .map((d, i) => {
      const x = (i / (data.length - 1)) * 280
      const y = 120 - (d.count / max) * 100
      return `${x},${y}`
    })
    .join(' ')
}

function getAreaPoints(data: { count: number }[], max: number): string {
  if (data.length === 0) return ''
  if (data.length === 1) return '0,120 0,60 280,60 280,120'

  const linePoints = data
    .map((d, i) => {
      const x = (i / (data.length - 1)) * 280
      const y = 120 - (d.count / max) * 100
      return `${x},${y}`
    })
    .join(' ')

  return `0,120 ${linePoints} 280,120`
}

function getProgressCircumference(value: number, total: number): number {
  if (total === 0) return 0
  const percentage = value / total
  return percentage * 314
}

function formatShortDate(dateStr: string): string {
  try {
    const date = new Date(dateStr)
    return `${date.getMonth() + 1}/${date.getDate()}`
  } catch {
    return dateStr
  }
}

function formatTime(isoString: string): string {
  try {
    const date = new Date(isoString)
    return date.toLocaleString('zh-CN', {
      month: 'short',
      day: 'numeric',
      hour: '2-digit',
      minute: '2-digit',
    })
  } catch {
    return isoString
  }
}

function truncate(str: string, maxLen: number): string {
  if (!str) return ''
  if (str.length <= maxLen) return str
  return str.slice(0, maxLen) + '…'
}
