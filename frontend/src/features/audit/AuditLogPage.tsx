import { useEffect, useState } from 'react'

import {
  formatAuditDetail,
  formatAuditTime,
  listAuditActionTypes,
  listAuditLogs,
  type AuditActionInfo,
  type AuditLogRecord,
} from './api'

const ACTION_COLORS: Record<string, string> = {
  LOGIN: 'action-chip--auth',
  PASSWORD_CHANGE: 'action-chip--auth',
  PATIENT_CREATE: 'action-chip--patient',
  PATIENT_UPDATE: 'action-chip--patient',
  PATIENT_DELETE: 'action-chip--patient',
  CONSULTATION_SUBMIT: 'action-chip--consultation',
  CONSULTATION_REVIEW: 'action-chip--consultation',
  KNOWLEDGE_IMPORT: 'action-chip--knowledge',
  KNOWLEDGE_UPDATE: 'action-chip--knowledge',
  KNOWLEDGE_DELETE: 'action-chip--knowledge',
  KNOWLEDGE_PUBLISH: 'action-chip--knowledge',
  USER_CREATE: 'action-chip--user',
  USER_UPDATE: 'action-chip--user',
  USER_DELETE: 'action-chip--user',
  USER_DISABLE: 'action-chip--user',
}

export function AuditLogPage() {
  const [logs, setLogs] = useState<AuditLogRecord[]>([])
  const [actions, setActions] = useState<AuditActionInfo[]>([])
  const [total, setTotal] = useState(0)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  const [filterAction, setFilterAction] = useState('')
  const [filterDateFrom, setFilterDateFrom] = useState('')
  const [filterDateTo, setFilterDateTo] = useState('')
  const [page, setPage] = useState(0)
  const [pageInput, setPageInput] = useState('1')
  const pageSize = 10

  useEffect(() => {
    let cancelled = false
    setLoading(true)

    async function load() {
      try {
        const [logList, actionList] = await Promise.all([listAuditLogs({
          action: filterAction || undefined,
          date_from: filterDateFrom || undefined,
          date_to: filterDateTo || undefined,
          limit: pageSize,
          offset: page * pageSize,
        }), listAuditActionTypes()])
        if (!cancelled) {
          setLogs(logList.logs)
          setTotal(logList.total)
          setActions(actionList)
          setError('')
        }
      } catch (err) {
        if (!cancelled) {
          setError(err instanceof Error ? err.message : '无法加载审计日志。')
        }
      } finally {
        if (!cancelled) {
          setLoading(false)
        }
      }
    }

    void load()
    return () => {
      cancelled = true
    }
  }, [filterAction, filterDateFrom, filterDateTo, page])

  useEffect(() => {
    setPageInput(String(page + 1))
  }, [page])

  function clearFilters() {
    setFilterAction('')
    setFilterDateFrom('')
    setFilterDateTo('')
    setPage(0)
  }

  const totalPages = Math.ceil(total / pageSize)

  return (
    <div className="page-stack page-stack--compact">
      <section className="section-block section-block--compact">
        <div className="workspace-header workspace-header--tight">
          <div>
            <h2>审计日志</h2>
            <p className="page-card__description">
              系统敏感操作记录，包含登录、患者档案、问诊提交、复核、知识资料、账号管理等操作。
            </p>
          </div>
          <div className="page-card__actions page-card__actions--inline">
            <span className="status-secondary">
              共 {total} 条记录
            </span>
          </div>
        </div>

        <div className="audit-filter-bar">
          <label className="form-field form-field--inline">
            <span>操作类型</span>
            <select
              value={filterAction}
              onChange={(e) => {
                setFilterAction(e.target.value)
                setPage(0)
              }}
            >
              <option value="">全部操作</option>
              {actions.map((action) => (
                <option key={action.code} value={action.code}>
                  {action.label}
                </option>
              ))}
            </select>
          </label>

          <label className="form-field form-field--inline">
            <span>起始日期</span>
            <input
              type="date"
              value={filterDateFrom}
              onChange={(e) => {
                setFilterDateFrom(e.target.value)
                setPage(0)
              }}
            />
          </label>

          <label className="form-field form-field--inline">
            <span>截止日期</span>
            <input
              type="date"
              value={filterDateTo}
              onChange={(e) => {
                setFilterDateTo(e.target.value)
                setPage(0)
              }}
            />
          </label>

          <button
            type="button"
            className="secondary-button"
            onClick={clearFilters}
          >
            清除筛选
          </button>
        </div>

        {error ? <p className="status-error">{error}</p> : null}

        {loading ? (
          <div className="audit-log-skeleton">
            {Array.from({ length: 5 }).map((_, i) => (
              <div key={i} className="audit-skeleton-row">
                <div className="skeleton-line skeleton-line--short" />
                <div className="skeleton-line skeleton-line--medium" />
                <div className="skeleton-line skeleton-line--long" />
              </div>
            ))}
          </div>
        ) : logs.length === 0 ? (
          <div className="summary-note summary-note--soft">
            <p>暂无符合条件的操作记录。</p>
          </div>
        ) : (
          <div className="audit-log-list">
            {logs.map((log) => (
              <article key={log.id} className="audit-log-row">
                <div className="audit-log-row__meta">
                  <span className={`action-chip ${ACTION_COLORS[log.action] ?? ''}`}>
                    {actions.find((a) => a.code === log.action)?.label ?? log.action}
                  </span>
                  <time className="audit-log-row__time">{formatAuditTime(log.created_at)}</time>
                </div>

                <div className="audit-log-row__info">
                  <div className="audit-log-row__user">
                    <strong>{log.user_name}</strong>
                    <span className="status-secondary">ID: {log.user_id}</span>
                  </div>

                  {log.target_type ? (
                    <div className="audit-log-row__target">
                      <span className="status-secondary">
                        目标：{log.target_type}
                        {log.target_id ? ` · ${log.target_id.slice(0, 8)}…` : ''}
                      </span>
                    </div>
                  ) : null}

                  {Object.keys(log.detail ?? {}).length > 0 ? (
                    <div className="audit-log-row__detail">
                      <span>{formatAuditDetail(log.detail)}</span>
                    </div>
                  ) : null}

                  {log.ip_address ? (
                    <span className="audit-log-row__ip status-secondary">
                      IP: {log.ip_address}
                    </span>
                  ) : null}
                </div>
              </article>
            ))}
          </div>
        )}

        {totalPages > 1 ? (
          <div className="pagination-controls">
            <div className="pagination-compact">
              <button
                type="button"
                className="pagination-nav-btn"
                onClick={() => setPage((p) => Math.max(0, p - 1))}
                disabled={page === 0}
                aria-label="上一页"
              >{'<'}</button>
              <input
                type="text"
                inputMode="numeric"
                className="pagination-page-field"
                value={pageInput}
                onChange={(e) => setPageInput(e.target.value)}
                onBlur={() => {
                  const n = parseInt(pageInput, 10)
                  const clamped = isNaN(n) ? 0 : Math.min(Math.max(n - 1, 0), totalPages - 1)
                  setPage(clamped)
                }}
                onKeyDown={(e) => {
                  if (e.key === 'Enter') {
                    const n = parseInt(pageInput, 10)
                    const clamped = isNaN(n) ? 0 : Math.min(Math.max(n - 1, 0), totalPages - 1)
                    setPage(clamped)
                    e.currentTarget.blur()
                  }
                }}
                aria-label="跳转到页码"
              />
              <span className="pagination-total">/{totalPages}页</span>
              <button
                type="button"
                className="pagination-nav-btn"
                onClick={() => setPage((p) => Math.min(totalPages - 1, p + 1))}
                disabled={page >= totalPages - 1}
                aria-label="下一页"
              >{'>'}</button>
            </div>
          </div>
        ) : null}
      </section>
    </div>
  )
}
