import { useEffect, useMemo, useState } from 'react'
import { useNavigate } from 'react-router-dom'

import { useAuth } from '../auth/auth'
import { DoctorReviewForm } from '../patients/DoctorReviewForm'
import {
  exportConsultationPdf,
  getReviewQueueCount,
  listReviewQueue,
  reviewConsultation,
  type ConsultationQueueRecord,
  type ConsultationReviewStatus,
} from '../patients/api'
import {
  createEmptyConsultationReviewDraft,
  getReviewDispositionLabel,
  getReviewStatusLabel,
  type ConsultationReviewFormState,
} from '../patients/consultationReview'

const queueTabs: Array<{ value: ConsultationReviewStatus; label: string }> = [
  { value: 'pending', label: '待复核' },
  { value: 'needs_followup', label: '需补充' },
  { value: 'reviewed', label: '已复核' },
]

export function ReviewQueuePage() {
  const navigate = useNavigate()
  const { session, user } = useAuth()
  const [activeTab, setActiveTab] = useState<ConsultationReviewStatus>('pending')
  const [queueItems, setQueueItems] = useState<ConsultationQueueRecord[]>([])
  const [selectedConsultationId, setSelectedConsultationId] = useState('')
  const [counts, setCounts] = useState<Record<ConsultationReviewStatus, number>>({
    pending: 0,
    reviewed: 0,
    needs_followup: 0,
  })
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [reviewSaving, setReviewSaving] = useState(false)
  const [reviewError, setReviewError] = useState('')
  const [reviewSuccess, setReviewSuccess] = useState('')
  const [exportingPdf, setExportingPdf] = useState(false)
  const [reviewDraft, setReviewDraft] = useState<ConsultationReviewFormState>(() => createEmptyConsultationReviewDraft())

  const selectedConsultation = useMemo(
    () => queueItems.find((item) => item.id === selectedConsultationId) ?? queueItems[0] ?? null,
    [queueItems, selectedConsultationId],
  )

  const selectedReviewDispositionLabel = getReviewDispositionLabel(selectedConsultation?.reviewDisposition ?? '')
  const currentDraftDispositionLabel = getReviewDispositionLabel(reviewDraft.reviewDisposition)
  const currentRiskFlags = selectedConsultation?.detectedFlags.length
    ? selectedConsultation.detectedFlags.join('、')
    : '暂未命中高危标记'
  const currentReviewAction = selectedConsultation
    ? selectedConsultation.reviewStatus === 'pending'
      ? currentDraftDispositionLabel
      : selectedReviewDispositionLabel
    : '待选择记录'
  const currentReviewNote = selectedConsultation
    ? selectedConsultation.reviewNote || '本次未填写额外复核备注。'
    : '待补充'

  useEffect(() => {
    let cancelled = false

    async function loadCounts() {
      const [pending, needsFollowup, reviewed] = await Promise.all([
        getReviewQueueCount('pending'),
        getReviewQueueCount('needs_followup'),
        getReviewQueueCount('reviewed'),
      ])
      if (!cancelled) {
        setCounts({ pending, needs_followup: needsFollowup, reviewed })
      }
    }

    void loadCounts().catch(() => {
      if (!cancelled) {
        setCounts({ pending: 0, needs_followup: 0, reviewed: 0 })
      }
    })

    return () => {
      cancelled = true
    }
  }, [])

  useEffect(() => {
    let cancelled = false

    async function loadQueue() {
      try {
        setLoading(true)
        setError('')
        const records = await listReviewQueue(activeTab)
        if (!cancelled) {
          setQueueItems(records)
          setSelectedConsultationId((current) =>
            records.some((item) => item.id === current) ? current : (records[0]?.id ?? ''),
          )
        }
      } catch (err) {
        if (!cancelled) {
          setQueueItems([])
          setSelectedConsultationId('')
          setError(err instanceof Error ? err.message : '无法加载审核队列。')
        }
      } finally {
        if (!cancelled) {
          setLoading(false)
        }
      }
    }

    void loadQueue()

    return () => {
      cancelled = true
    }
  }, [activeTab])

  useEffect(() => {
    if (!selectedConsultation) {
      setReviewDraft(createEmptyConsultationReviewDraft())
      setReviewError('')
      setReviewSuccess('')
      return
    }

    setReviewDraft({
      reviewDisposition: selectedConsultation.reviewDisposition || 'accept',
      reviewNote: selectedConsultation.reviewNote,
    })
    setReviewError('')
    setReviewSuccess('')
  }, [selectedConsultation])

  function updateReviewDraft<K extends keyof ConsultationReviewFormState>(
    field: K,
    value: ConsultationReviewFormState[K],
  ) {
    setReviewDraft((current) => ({
      ...current,
      [field]: value,
    }))
    setReviewError('')
    setReviewSuccess('')
  }

  async function refreshQueueAndCounts(nextTab = activeTab) {
    const [records, pending, needsFollowup, reviewed] = await Promise.all([
      listReviewQueue(nextTab),
      getReviewQueueCount('pending'),
      getReviewQueueCount('needs_followup'),
      getReviewQueueCount('reviewed'),
    ])
    setQueueItems(records)
    setCounts({ pending, needs_followup: needsFollowup, reviewed })
    setSelectedConsultationId(records[0]?.id ?? '')
  }

  async function handleSubmitReview(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (!selectedConsultation || !session) {
      return
    }

    try {
      setReviewSaving(true)
      setReviewError('')
      setReviewSuccess('')

      await reviewConsultation(selectedConsultation.id, {
        reviewDisposition: reviewDraft.reviewDisposition,
        reviewNote: reviewDraft.reviewNote,
      })

      await refreshQueueAndCounts(activeTab)
      setReviewSuccess(
        reviewDraft.reviewDisposition === 'needs_followup'
          ? '复核已保存，并标记为需补充随访。'
          : '复核已保存。',
      )
    } catch (err) {
      setReviewError(err instanceof Error ? err.message : '保存复核失败。')
    } finally {
      setReviewSaving(false)
    }
  }

  async function handleExportPdf() {
    if (!selectedConsultation) {
      return
    }

    try {
      setExportingPdf(true)
      setReviewError('')
      const { blob, fileName } = await exportConsultationPdf(selectedConsultation.id)
      const url = window.URL.createObjectURL(blob)
      const link = document.createElement('a')
      link.href = url
      link.download = fileName
      document.body.appendChild(link)
      link.click()
      link.remove()
      window.URL.revokeObjectURL(url)
    } catch (err) {
      setReviewError(err instanceof Error ? err.message : '导出 PDF 失败。')
    } finally {
      setExportingPdf(false)
    }
  }

  function handlePreviewPdf() {
    if (!selectedConsultation) {
      return
    }
    navigate(`/consultations/${selectedConsultation.id}/pdf`)
  }

  return (
    <div className="page-stack page-stack--compact">
      <section className="hero-section">
        <div className="editorial-header">
          <span className="editorial-kicker">医生复核</span>
          <h2 className="dashboard-title">围绕当前待处理记录完成复核与后续处置</h2>
          <p className="hero-copy">先定位当前记录，再直接完成复核动作；详细病情放在下方继续查看。</p>
        </div>
      </section>

      <section className="section-block intake-layout editorial-split">
        <div className="intake-main patients-main-column">
          <section className="page-card">
            <div className="workspace-header">
              <div>
                <h2>复核列表</h2>
                <p className="page-card__description">按当前状态查看需要处理的记录。</p>
              </div>
            </div>

            <div className="workspace-tabs">
              {queueTabs.map((tab) => (
                <button
                  key={tab.value}
                  type="button"
                  className={tab.value === activeTab ? 'workspace-tab workspace-tab--active' : 'workspace-tab'}
                  onClick={() => setActiveTab(tab.value)}
                >
                  {tab.label}（{counts[tab.value]}）
                </button>
              ))}
            </div>

            {loading ? <p className="page-card__description">复核列表加载中…</p> : null}
            {error ? <p className="status-error">{error}</p> : null}

            {!loading && !error && queueItems.length === 0 ? (
              <div className="summary-note summary-note--soft">
                <p>当前状态下暂无记录。</p>
              </div>
            ) : null}

            {!loading && !error && queueItems.length > 0 ? (
              <div className="timeline-list">
                {queueItems.map((item) => (
                  <article
                    key={item.id}
                    className={`timeline-item timeline-item--selectable ${item.id === selectedConsultation?.id ? 'timeline-item--active' : ''}`}
                    onClick={() => setSelectedConsultationId(item.id)}
                  >
                    <div className="timeline-item__header">
                      <div>
                        <strong>{item.patientName || item.patientId}</strong>
                        <p>{item.chiefComplaint || '待补充主诉'}</p>
                      </div>
                      <div className="timeline-item__badges">
                        <span className="module-status">{item.riskLevel || '待评估'}</span>
                        <span className="module-status">{getReviewStatusLabel(item.reviewStatus)}</span>
                      </div>
                    </div>
                    <div className="summary-list timeline-item__summary summary-list--inline">
                      <div>
                        <span>等待时长</span>
                        <strong>{item.waitingDurationLabel || '刚刚进入队列'}</strong>
                      </div>
                      <div>
                        <span>当前建议</span>
                        <strong>{item.referralSuggestion || '待补充'}</strong>
                      </div>
                    </div>
                  </article>
                ))}
              </div>
            ) : null}
          </section>
        </div>

        <aside className="intake-sidepanel rag-sidepanel">
          <section className="page-card">
            <div className="workspace-header">
              <div>
                <h2>当前记录</h2>
                <p className="page-card__description">先确认当前风险与处置方向，再继续详细阅读与导出。</p>
              </div>
            </div>

            {selectedConsultation ? (
              <>
                <div className="summary-list summary-list--inline">
                  <div>
                    <span>当前对象</span>
                    <strong>{selectedConsultation.patientName || selectedConsultation.patientId}</strong>
                  </div>
                  <div>
                    <span>当前风险</span>
                    <strong>{selectedConsultation.riskLevel || '待评估'}</strong>
                  </div>
                  <div>
                    <span>当前建议</span>
                    <strong>{selectedConsultation.referralSuggestion || '待补充'}</strong>
                  </div>
                  <div>
                    <span>等待时长</span>
                    <strong>{selectedConsultation.waitingDurationLabel || '刚刚进入队列'}</strong>
                  </div>
                </div>

                <div className="review-highlight-panel review-highlight-panel--compact">
                  <div>
                    <span>风险标记</span>
                    <strong>{currentRiskFlags}</strong>
                  </div>
                  <div>
                    <span>复核状态</span>
                    <strong>{getReviewStatusLabel(selectedConsultation.reviewStatus)}</strong>
                  </div>
                  <div>
                    <span>当前复核动作</span>
                    <strong>{currentReviewAction}</strong>
                  </div>
                </div>

                {reviewError ? <p className="status-error">{reviewError}</p> : null}
                {reviewSuccess ? <p className="status-success">{reviewSuccess}</p> : null}

                <section className="doctor-review-section doctor-review-section--compact">
                  <div className="workspace-header workspace-header--tight">
                    <div>
                      <h2>当前复核动作</h2>
                      <p className="page-card__description">首屏只保留当前摘要与复核动作，详细问诊信息按需展开。</p>
                    </div>
                  </div>

                  {selectedConsultation.reviewStatus === 'pending' ? (
                    <DoctorReviewForm
                      reviewDisposition={reviewDraft.reviewDisposition}
                      reviewNote={reviewDraft.reviewNote}
                      doctorLabel={user ? `${user.displayName} / ${user.department} / ${user.title}` : undefined}
                      description="先完成本次复核，再按需查看下方详细病情或导出报告。"
                      notePlaceholder="补充线下判断、追问点、后续随访或转诊理由。"
                      submitLabel="保存复核"
                      submittingLabel="保存中…"
                      submitDisabled={!session || reviewSaving}
                      submitting={reviewSaving}
                      onSubmit={handleSubmitReview}
                      onReviewDispositionChange={(value) => updateReviewDraft('reviewDisposition', value)}
                      onReviewNoteChange={(value) => updateReviewDraft('reviewNote', value)}
                    />
                  ) : (
                    <div className="summary-note summary-note--accent">
                      <p>
                        <strong>复核结论：</strong>
                        {currentReviewAction}
                      </p>
                      <p>
                        <strong>复核医生：</strong>
                        {selectedConsultation.reviewedByDoctorName || '待补充'}
                      </p>
                      <p>
                        <strong>复核备注：</strong>
                        {currentReviewNote}
                      </p>
                    </div>
                  )}
                </section>

                <details className="workspace-detail-group">
                  <summary>问诊细节</summary>
                  <ul className="page-card__list consultation-review-list">
                    <li>
                      <strong>主诉：</strong>
                      {selectedConsultation.chiefComplaint || '待补充'}
                    </li>
                    <li>
                      <strong>现病史：</strong>
                      {selectedConsultation.presentIllness || '待补充'}
                    </li>
                    <li>
                      <strong>生命体征：</strong>
                      {selectedConsultation.vitalSigns || '待补充'}
                    </li>
                    <li>
                      <strong>风险标记：</strong>
                      {currentRiskFlags}
                    </li>
                    <li>
                      <strong>转诊建议：</strong>
                      {selectedConsultation.referralSuggestion || '待补充'}
                    </li>
                  </ul>
                </details>

                <details className="workspace-detail-group">
                  <summary>附加操作</summary>
                  <div className="page-card__actions page-card__actions--inline">
                    <button type="button" className="secondary-button" onClick={handlePreviewPdf}>
                      预览 PDF
                    </button>
                    <button type="button" className="secondary-button" onClick={handleExportPdf} disabled={exportingPdf}>
                      {exportingPdf ? '导出中…' : '下载 PDF'}
                    </button>
                  </div>
                </details>
              </>
            ) : (
              <div className="summary-note summary-note--soft">
                <p>当前未选中记录。</p>
              </div>
            )}
          </section>
        </aside>
      </section>
    </div>
  )
}
