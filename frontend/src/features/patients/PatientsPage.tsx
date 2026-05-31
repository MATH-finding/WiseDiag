import { useEffect, useMemo, useState } from 'react'
import { useNavigate, useSearchParams } from 'react-router-dom'

import { useAuth } from '../auth/auth'
import { useRiskReview } from '../intake/riskReview'
import { DoctorReviewForm } from './DoctorReviewForm'
import {
  createConsultation,
  createEmptyPatientDraft,
  createPatient,
  deletePatient,
  exportConsultationPdf,
  listConsultations,
  listPatients,
  reviewConsultation,
  toConsultationReplayDraft,
  updatePatient,
  type ConsultationRecord,
  type PatientRecord,
  type PatientUpsertPayload,
} from './api'
import {
  createEmptyConsultationReviewDraft,
  getReviewBadgeClassName,
  getReviewDispositionLabel,
  getReviewStatusLabel,
  type ConsultationReviewFormState,
} from './consultationReview'

type PatientFormMode = 'create' | 'edit'
type PatientWorkspaceTab = 'overview' | 'timeline' | 'review' | 'edit'
type PatientsViewMode = 'selection' | 'workspace'

type PatientFormState = PatientUpsertPayload

export function PatientsPage() {
  const navigate = useNavigate()
  const [searchParams, setSearchParams] = useSearchParams()
  const { session, user } = useAuth()
  const requestedSelectedPatientId = searchParams.get('selectedPatientId') ?? ''
  const [patients, setPatients] = useState<PatientRecord[]>([])
  const [selectedPatientId, setSelectedPatientId] = useState('')
  const [searchText, setSearchText] = useState('')
  const [loading, setLoading] = useState(true)
  const [errorMessage, setErrorMessage] = useState('')
  const [saving, setSaving] = useState(false)
  const [saveError, setSaveError] = useState('')
  const [deleting, setDeleting] = useState(false)
  const [deleteError, setDeleteError] = useState('')
  const [timeline, setTimeline] = useState<ConsultationRecord[]>([])
  const [timelineLoading, setTimelineLoading] = useState(false)
  const [timelineError, setTimelineError] = useState('')
  const [timelineSaving, setTimelineSaving] = useState(false)
  const [timelineSaveError, setTimelineSaveError] = useState('')
  const [selectedConsultationId, setSelectedConsultationId] = useState('')
  const [reviewDraft, setReviewDraft] = useState<ConsultationReviewFormState>(() => createEmptyConsultationReviewDraft())
  const [reviewSaving, setReviewSaving] = useState(false)
  const [reviewError, setReviewError] = useState('')
  const [reviewSuccess, setReviewSuccess] = useState('')
  const [exportingPdf, setExportingPdf] = useState(false)
  const [patientFormMode, setPatientFormMode] = useState<PatientFormMode>('edit')
  const [patientDraft, setPatientDraft] = useState<PatientFormState>(() => createEmptyPatientDraft())
  const [workspaceTab, setWorkspaceTab] = useState<PatientWorkspaceTab>('overview')
  const [viewMode, setViewMode] = useState<PatientsViewMode>('selection')

  useEffect(() => {
    let cancelled = false
    setLoading(true)
    setErrorMessage('')

    listPatients(searchText)
      .then((records) => {
        if (cancelled) {
          return
        }

        setPatients(records)
        setSelectedPatientId((current) => {
          if (records.length === 0) {
            return ''
          }

          if (requestedSelectedPatientId && records.some((patient) => patient.id === requestedSelectedPatientId)) {
            return requestedSelectedPatientId
          }

          if (records.some((patient) => patient.id === current)) {
            return current
          }

          return ''
        })
      })
      .catch((error: unknown) => {
        if (cancelled) {
          return
        }

        setPatients([])
        setSelectedPatientId('')
        setErrorMessage(getErrorMessage(error, '无法加载患者档案，请稍后重试。'))
      })
      .finally(() => {
        if (!cancelled) {
          setLoading(false)
        }
      })

    return () => {
      cancelled = true
    }
  }, [searchText, requestedSelectedPatientId])

  useEffect(() => {
    if (!requestedSelectedPatientId) {
      return
    }

    if (!patients.some((patient) => patient.id === requestedSelectedPatientId)) {
      return
    }

    setSelectedPatientId(requestedSelectedPatientId)
    setPatientFormMode('edit')
    setViewMode('workspace')
    setSearchParams((current) => {
      const next = new URLSearchParams(current)
      next.delete('selectedPatientId')
      return next
    })
  }, [patients, requestedSelectedPatientId, setSearchParams])

  const selectedPatient = useMemo(
    () => patients.find((patient) => patient.id === selectedPatientId) ?? null,
    [patients, selectedPatientId],
  )

  const selectedConsultation = useMemo(
    () => timeline.find((consultation) => consultation.id === selectedConsultationId) ?? timeline[0] ?? null,
    [timeline, selectedConsultationId],
  )


  useEffect(() => {
    if (timeline.length === 0) {
      setSelectedConsultationId('')
      return
    }

    if (!timeline.some((consultation) => consultation.id === selectedConsultationId)) {
      setSelectedConsultationId(timeline[0].id)
    }
  }, [timeline, selectedConsultationId])

  useEffect(() => {
    if (patientFormMode === 'edit' && selectedPatient) {
      setPatientDraft(toPatientDraft(selectedPatient))
      setSaveError('')
      setDeleteError('')
    }
  }, [patientFormMode, selectedPatient])

  useEffect(() => {
    if (!selectedPatientId) {
      setTimeline([])
      setSelectedConsultationId('')
      setTimelineError('')
      setTimelineSaving(false)
      setTimelineSaveError('')
      setTimelineLoading(false)
      setReviewDraft(createEmptyConsultationReviewDraft())
      setReviewSaving(false)
      setReviewError('')
      setReviewSuccess('')
      return
    }

    let cancelled = false
    setTimelineLoading(true)
    setTimelineError('')
    setTimelineSaveError('')

    listConsultations(selectedPatientId)
      .then((records) => {
        if (!cancelled) {
          setTimeline(records)
        }
      })
      .catch((error: unknown) => {
        if (!cancelled) {
          setTimeline([])
          setTimelineError(getErrorMessage(error, '无法加载问诊时间轴，请稍后重试。'))
        }
      })
      .finally(() => {
        if (!cancelled) {
          setTimelineLoading(false)
        }
      })

    return () => {
      cancelled = true
    }
  }, [selectedPatientId])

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

  const selectedRiskReview = useRiskReview(
    {
      chiefComplaint: selectedPatient?.chiefComplaint ?? '',
      presentIllness: selectedPatient?.presentIllness ?? '',
      specialPopulation: selectedPatient?.specialPopulation ?? '',
      vitalSigns: selectedPatient?.vitalSigns ?? '',
    },
    { debounceMs: selectedPatient ? 0 : 320 },
  )

  const draftRiskReview = useRiskReview(
    {
      chiefComplaint: patientFormMode === 'create' ? patientDraft.chiefComplaint : '',
      presentIllness: patientFormMode === 'create' ? patientDraft.presentIllness : '',
      specialPopulation: patientFormMode === 'create' ? patientDraft.specialPopulation : '',
      vitalSigns: patientFormMode === 'create' ? patientDraft.vitalSigns : '',
    },
    { debounceMs: 240 },
  )

  function handleSelectPatient(patient: PatientRecord) {
    setSelectedPatientId(patient.id)
    setSelectedConsultationId('')
    setPatientFormMode('edit')
    setWorkspaceTab('overview')
    setViewMode('workspace')
    setPatientDraft(toPatientDraft(patient))
    setSaveError('')
    setDeleteError('')
  }

  function handleBackToSelection() {
    setViewMode('selection')
    setPatientFormMode('edit')
    setWorkspaceTab('overview')
    setSaveError('')
    setDeleteError('')
    setReviewError('')
    setReviewSuccess('')
  }

  function handleCreateMode() {
    setPatientFormMode('create')
    setWorkspaceTab('edit')
    setViewMode('workspace')
    setSelectedPatientId('')
    setSelectedConsultationId('')
    setPatientDraft(createEmptyPatientDraft())
    setSaveError('')
    setDeleteError('')
  }

  function updateDraft<K extends keyof PatientFormState>(field: K, value: PatientFormState[K]) {
    setPatientDraft((current) => ({
      ...current,
      [field]: value,
    }))
  }

  function updateChronicTags(value: string) {
    setPatientDraft((current) => ({
      ...current,
      chronicTags: value
        .split(/[,，、]/)
        .map((tag) => tag.trim())
        .filter(Boolean),
    }))
  }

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

  async function refreshPatients(nextSelectedPatientId?: string) {
    const records = await listPatients(searchText)
    setPatients(records)
    setSelectedPatientId(() => {
      if (records.length === 0) {
        return ''
      }

      if (nextSelectedPatientId && records.some((patient) => patient.id === nextSelectedPatientId)) {
        return nextSelectedPatientId
      }

      if (selectedPatientId && records.some((patient) => patient.id === selectedPatientId)) {
        return selectedPatientId
      }

      return ''
    })
  }

  async function handleSubmit(event: { preventDefault(): void }) {
    event.preventDefault()
    setSaving(true)
    setSaveError('')
    setDeleteError('')

    try {
      if (patientFormMode === 'create') {
        const createdPatient = await createPatient(patientDraft)
        await refreshPatients(createdPatient.id)
        setPatientFormMode('edit')
        setViewMode('workspace')
        setPatientDraft(toPatientDraft(createdPatient))
        return
      }

      if (!selectedPatient) {
        throw new Error('当前没有可编辑的患者档案')
      }

      const updatedPatient = await updatePatient(selectedPatient.id, patientDraft)
      await refreshPatients(updatedPatient.id)
      setPatientDraft(toPatientDraft(updatedPatient))
    } catch (error: unknown) {
      setSaveError(getErrorMessage(error, '保存患者档案失败，请稍后重试。'))
    } finally {
      setSaving(false)
    }
  }

  async function handleDeleteSelectedPatient() {
    if (!selectedPatient) {
      return
    }

    setDeleting(true)
    setDeleteError('')
    setSaveError('')

    try {
      await deletePatient(selectedPatient.id)
      await refreshPatients()
      setTimeline([])
      setSelectedConsultationId('')
      setTimelineError('')
      setTimelineSaveError('')
      if (patientFormMode === 'edit') {
        setPatientDraft(createEmptyPatientDraft())
      }
    } catch (error: unknown) {
      setDeleteError(getErrorMessage(error, '删除患者档案失败，请稍后重试。'))
    } finally {
      setDeleting(false)
    }
  }

  async function handleCreateTimelineSnapshot() {
    if (!selectedPatient) {
      return
    }

    setTimelineSaving(true)
    setTimelineSaveError('')

    try {
      const createdConsultation = await createConsultation(selectedPatient.id, {
        ageSnapshot: selectedPatient.age,
        genderSnapshot: selectedPatient.gender,
        specialPopulation: selectedPatient.specialPopulation,
        chiefComplaint: selectedPatient.chiefComplaint,
        presentIllness: selectedPatient.presentIllness,
        pastHistory: selectedPatient.pastHistory,
        allergyHistory: selectedPatient.allergyHistory,
        medicationHistory: selectedPatient.medicationHistory,
        vitalSigns: selectedPatient.vitalSigns,
        chronicTags: selectedPatient.chronicTags,
        doctorNote: selectedPatient.lastDoctorNote,
        visitDate: selectedPatient.lastVisit,
        riskLevel: selectedRiskReview.riskLevel,
        detectedFlags: selectedRiskReview.detectedFlags,
        referralSuggestion: selectedRiskReview.referralSuggestion,
        safetyNote: selectedRiskReview.safetyNote,
        disclaimer: selectedRiskReview.disclaimer,
      })
      setTimeline((current) => [createdConsultation, ...current])
      setSelectedConsultationId(createdConsultation.id)
    } catch (error: unknown) {
      setTimelineSaveError(getErrorMessage(error, '保存时间轴快照失败，请稍后重试。'))
    } finally {
      setTimelineSaving(false)
    }
  }

  async function handleSubmitConsultationReview(event: { preventDefault(): void }) {
    event.preventDefault()

    if (!selectedConsultation || !session) {
      return
    }

    setReviewSaving(true)
    setReviewError('')
    setReviewSuccess('')

    try {
      const updatedConsultation = await reviewConsultation(selectedConsultation.id, {
        reviewDisposition: reviewDraft.reviewDisposition,
        reviewNote: reviewDraft.reviewNote,
      })

      setTimeline((current) =>
        current.map((consultation) =>
          consultation.id === updatedConsultation.id ? updatedConsultation : consultation,
        ),
      )
      setReviewDraft({
        reviewDisposition: updatedConsultation.reviewDisposition || reviewDraft.reviewDisposition,
        reviewNote: updatedConsultation.reviewNote,
      })
      setReviewSuccess(
        updatedConsultation.reviewStatus === 'needs_followup'
          ? '医生复核已保存，并已标记为需补充随访。'
          : '医生复核已保存。',
      )
    } catch (error: unknown) {
      setReviewError(getErrorMessage(error, '保存医生复核失败，请稍后重试。'))
    } finally {
      setReviewSaving(false)
    }
  }

  function handleReplayConsultation() {
    if (!selectedConsultation || !selectedPatient) {
      return
    }

    const replayDraft = toConsultationReplayDraft(selectedConsultation, selectedPatient)
    navigate('/intake', {
      state: {
        replayDraft,
      },
    })
  }

  function handlePreviewConsultationPdf() {
    if (!selectedConsultation) {
      return
    }
    navigate(`/consultations/${selectedConsultation.id}/pdf`)
  }

  async function handleExportConsultationPdf() {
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
    } catch (error: unknown) {
      setReviewError(getErrorMessage(error, '导出 PDF 报告失败，请稍后重试。'))
    } finally {
      setExportingPdf(false)
    }
  }

  const canCreateTimelineSnapshot =
    !!selectedPatient &&
    selectedRiskReview.state !== 'loading' &&
    selectedRiskReview.state !== 'idle' &&
    selectedPatient.chiefComplaint.trim() !== ''

  const isCreatingPatient = patientFormMode === 'create'
  const workspaceRiskReview = isCreatingPatient ? draftRiskReview : selectedRiskReview
  const workspaceTitle = isCreatingPatient ? patientDraft.patientName || '新建患者档案' : selectedPatient?.patientName || '患者工作区'
  const workspaceIdentity = isCreatingPatient
    ? `${patientDraft.patientName || '待命名'} / ${patientDraft.gender || '未填'} / ${patientDraft.age || '未填'} 岁`
    : selectedPatient
      ? `${selectedPatient.patientName} / ${selectedPatient.gender || '未填'} / ${selectedPatient.age || '未填'} 岁`
      : '待选择患者'
  const workspaceComplaint = isCreatingPatient
    ? patientDraft.chiefComplaint || '待补充主诉'
    : selectedPatient?.chiefComplaint || '待补充主诉'
  const currentPatientAction = selectedConsultation
    ? `${getReviewStatusLabel(selectedConsultation.reviewStatus)} · ${selectedConsultation.referralSuggestion || '待补充转诊建议'}`
    : canCreateTimelineSnapshot
      ? '可写入当前问诊快照'
      : '先补充主诉后再继续'
  const currentWorkspaceAction = isCreatingPatient
    ? patientDraft.patientName.trim() || patientDraft.chiefComplaint.trim()
      ? '完善信息后创建患者档案'
      : '先填写基本信息与主诉'
    : currentPatientAction
  const selectedRiskFlags =
    selectedRiskReview.detectedFlags.length > 0 ? selectedRiskReview.detectedFlags.join('、') : '暂未命中高危标记'
  const workspaceBackgroundSummary = isCreatingPatient
    ? [
        patientDraft.pastHistory || '既往史待补充',
        patientDraft.allergyHistory || '过敏史待补充',
        patientDraft.medicationHistory || '用药史待补充',
      ].join('；')
    : [
        selectedPatient?.pastHistory || '既往史待补充',
        selectedPatient?.allergyHistory || '过敏史待补充',
        selectedPatient?.medicationHistory || '用药史待补充',
      ].join('；')
  const workspaceDoctorNote = isCreatingPatient
    ? patientDraft.lastDoctorNote || '待补充'
    : selectedPatient?.lastDoctorNote || '待补充'
  const consultationRiskFlags =
    selectedConsultation?.detectedFlags.length ? selectedConsultation.detectedFlags.join('、') : '暂未命中高危标记'
  const currentReviewResultLabel = selectedConsultation
    ? selectedConsultation.reviewStatus === 'pending'
      ? getReviewDispositionLabel(reviewDraft.reviewDisposition)
      : getReviewDispositionLabel(selectedConsultation.reviewDisposition)
    : '待补充'
  const currentReviewNote = selectedConsultation
    ? selectedConsultation.reviewStatus === 'pending'
      ? reviewDraft.reviewNote || '当前未填写额外复核备注。'
      : selectedConsultation.reviewNote || '本次未填写额外复核备注。'
    : '待补充'
  const selectedConsultationSummaryDate = selectedConsultation
    ? selectedConsultation.visitDate || formatConsultationDate(selectedConsultation.createdAt)
    : '暂无历史快照'

  return (
    <div className="page-stack page-stack--compact">
      <section className="hero-section">
        <div className="editorial-header">
          <span className="editorial-kicker">患者档案</span>
          <h2 className="dashboard-title">围绕当前患者查看档案摘要、时间轴、复核与维护信息</h2>
          <p className="hero-copy">先选择患者，再进入当前需要处理的记录或档案操作。</p>
        </div>
      </section>

      {viewMode === 'selection' ? (
        <section className="section-block">
          <section className="page-card">
            <div className="workspace-header">
              <div>
                <h2>患者选择</h2>
                <p className="page-card__description">先按姓名或编号定位患者，再进入档案工作页继续处理。</p>
              </div>
              <button type="button" className="secondary-button" onClick={handleCreateMode}>
                新建患者档案
              </button>
            </div>

            <div className="intake-form-grid">
              <label className="form-field form-field--full">
                <span>搜索患者</span>
                <input
                  value={searchText}
                  onChange={(event) => setSearchText(event.target.value)}
                  placeholder="输入患者编号或姓名"
                />
              </label>
            </div>

            {loading ? <p className="page-card__description">患者档案加载中…</p> : null}
            {!loading && errorMessage ? <p className="status-error">{errorMessage}</p> : null}
            {!loading && !errorMessage && patients.length === 0 ? (
              <p className="page-card__description">当前没有匹配的患者档案。</p>
            ) : null}

            {!loading && !errorMessage && patients.length > 0 ? (
              <div className="patients-list">
                {patients.map((patient) => (
                  <PatientListItem
                    key={patient.id}
                    patient={patient}
                    isSelected={patient.id === selectedPatientId}
                    onSelect={() => handleSelectPatient(patient)}
                  />
                ))}
              </div>
            ) : null}
          </section>
        </section>
      ) : (
        <section className="section-block">
          <section className="page-card">
            <div className="workspace-header">
              <div>
                <h2>{workspaceTitle}</h2>
                <p className="page-card__description">
                  {isCreatingPatient ? '先补全基本信息与当前病情，再创建患者档案。' : selectedPatient ? '围绕当前患者继续处理档案、时间轴与复核动作。' : '当前患者未找到，请返回患者选择页重新定位。'}
                </p>
              </div>
              <div className="page-card__actions page-card__actions--inline patient-workspace-actions">
                <button type="button" className="secondary-button" onClick={handleBackToSelection}>
                  返回患者选择
                </button>
                {!isCreatingPatient ? (
                  <button type="button" className="secondary-button" onClick={handleCreateMode}>
                    新建患者档案
                  </button>
                ) : null}
              </div>
            </div>

            {selectedPatient || isCreatingPatient ? (
              <>
                <div className="summary-list summary-list--inline patient-profile-summary">
                  <div>
                    <span>当前对象</span>
                    <strong>{workspaceIdentity}</strong>
                  </div>
                  <div>
                    <span>当前主诉</span>
                    <strong>{workspaceComplaint}</strong>
                  </div>
                  <div>
                    <span>当前风险</span>
                    <strong>{workspaceRiskReview.riskLevel}</strong>
                  </div>
                  <div>
                    <span>当前动作</span>
                    <strong>{currentWorkspaceAction}</strong>
                  </div>
                </div>

                {isCreatingPatient ? null : (
                  <div className="workspace-tabs">
                    <button
                      type="button"
                      className={workspaceTab === 'overview' ? 'workspace-tab workspace-tab--active' : 'workspace-tab'}
                      onClick={() => setWorkspaceTab('overview')}
                    >
                      档案概览
                    </button>
                    <button
                      type="button"
                      className={workspaceTab === 'timeline' ? 'workspace-tab workspace-tab--active' : 'workspace-tab'}
                      onClick={() => setWorkspaceTab('timeline')}
                    >
                      问诊时间轴
                    </button>
                    <button
                      type="button"
                      className={workspaceTab === 'review' ? 'workspace-tab workspace-tab--active' : 'workspace-tab'}
                      onClick={() => setWorkspaceTab('review')}
                    >
                      医生复核
                    </button>
                    <button
                      type="button"
                      className={workspaceTab === 'edit' ? 'workspace-tab workspace-tab--active' : 'workspace-tab'}
                      onClick={() => setWorkspaceTab('edit')}
                    >
                      编辑档案
                    </button>
                  </div>
                )}

                {workspaceTab === 'overview' ? (
                  <>
                    <div className="workspace-header workspace-header--tight">
                      <div>
                        <h2>当前患者摘要</h2>
                        <p className="page-card__description">首屏先看当前情况与后续动作，完整背景信息按需展开。</p>
                      </div>
                    </div>

                    <div className="summary-list summary-list--inline">
                      <div>
                        <span>特殊人群</span>
                        <strong>{selectedPatient?.specialPopulation || '无'}</strong>
                      </div>
                      <div>
                        <span>最近就诊</span>
                        <strong>{selectedPatient?.lastVisit || '待补充'}</strong>
                      </div>
                      <div>
                        <span>命中依据</span>
                        <strong>{selectedRiskFlags}</strong>
                      </div>
                      <div>
                        <span>转诊建议</span>
                        <strong>{selectedRiskReview.referralSuggestion}</strong>
                      </div>
                    </div>

                    <details className="workspace-detail-group" open>
                      <summary>当前情况</summary>
                      <ul className="page-card__list consultation-review-list">
                        <li>
                          <strong>现病史：</strong>
                          {selectedPatient?.presentIllness || '待补充现病史'}
                        </li>
                        <li>
                          <strong>生命体征：</strong>
                          {selectedPatient?.vitalSigns || '待补充'}
                        </li>
                      </ul>
                    </details>

                    <details className="workspace-detail-group">
                      <summary>背景信息</summary>
                      <ul className="page-card__list consultation-review-list">
                        <li>
                          <strong>既往 / 过敏 / 用药：</strong>
                          {workspaceBackgroundSummary}
                        </li>
                        <li>
                          <strong>慢病 / 重点标签：</strong>
                          {selectedPatient?.chronicTags.length ? selectedPatient.chronicTags.join('、') : '待补充'}
                        </li>
                        <li>
                          <strong>最近医生备注：</strong>
                          {workspaceDoctorNote}
                        </li>
                      </ul>
                    </details>

                    <div className="summary-note">
                      <p>
                        <strong>安全提示：</strong>
                        {selectedRiskReview.safetyNote}
                      </p>
                      <p>{selectedRiskReview.disclaimer}</p>
                    </div>
                  </>
                ) : null}

                {workspaceTab === 'timeline' ? (
                  <>
                    <div className="workspace-header workspace-header--tight">
                      <div>
                        <h2>当前问诊记录</h2>
                        <p className="page-card__description">优先查看当前选中快照，再向下翻看历史记录。</p>
                      </div>
                      <button
                        type="button"
                        className="primary-button"
                        onClick={handleCreateTimelineSnapshot}
                        disabled={!canCreateTimelineSnapshot || timelineSaving}
                      >
                        {timelineSaving ? '保存中…' : '写入当前快照'}
                      </button>
                    </div>

                    <div className="summary-list summary-list--inline">
                      <div>
                        <span>当前记录</span>
                        <strong>{selectedConsultationSummaryDate}</strong>
                      </div>
                      <div>
                        <span>当前风险</span>
                        <strong>{selectedConsultation?.riskLevel || selectedRiskReview.riskLevel}</strong>
                      </div>
                      <div>
                        <span>当前状态</span>
                        <strong>{selectedConsultation ? getReviewStatusLabel(selectedConsultation.reviewStatus) : '待写入首条快照'}</strong>
                      </div>
                      <div>
                        <span>当前建议</span>
                        <strong>{selectedConsultation?.referralSuggestion || selectedRiskReview.referralSuggestion}</strong>
                      </div>
                    </div>

                    {selectedRiskReview.state === 'loading' ? <p className="page-card__description">风险摘要同步中，完成后即可写入快照。</p> : null}
                    {selectedRiskReview.state === 'idle' ? <p className="page-card__description">请先补充主诉后再保存快照。</p> : null}
                    {timelineSaveError ? <p className="status-error">{timelineSaveError}</p> : null}
                    {timelineLoading ? <p className="page-card__description">问诊时间轴加载中…</p> : null}
                    {!timelineLoading && !timelineError && timeline.length >= 2 ? (
                      <PatientTrendSummary consultations={timeline} />
                    ) : null}
                    {!timelineLoading && !timelineError && timeline.length === 0 ? (
                      <p className="page-card__description">当前患者还没有历史快照。</p>
                    ) : null}
                    {!timelineLoading && timelineError ? <p className="status-error">{timelineError}</p> : null}
                    {!timelineLoading && !timelineError && timeline.length > 0 ? (
                      <div className="timeline-list">
                        {timeline.map((consultation) => {
                          const isSelected = consultation.id === selectedConsultation?.id

                          return (
                            <button
                              key={consultation.id}
                              type="button"
                              className={isSelected ? 'timeline-item timeline-item--active' : 'timeline-item'}
                              onClick={() => setSelectedConsultationId(consultation.id)}
                            >
                              <div className="timeline-item__header">
                                <div>
                                  <strong>{consultation.visitDate || formatConsultationDate(consultation.createdAt)}</strong>
                                  <p>{consultation.chiefComplaint || '待补充主诉'}</p>
                                </div>
                                <div className="timeline-item__badges">
                                  <span className="module-status">{consultation.riskLevel || '待评估'}</span>
                                  <span className={getReviewBadgeClassName(consultation.reviewStatus)}>
                                    {getReviewStatusLabel(consultation.reviewStatus)}
                                  </span>
                                </div>
                              </div>

                              <div className="summary-list timeline-item__summary summary-list--inline">
                                <div>
                                  <span>转诊建议</span>
                                  <strong>{consultation.referralSuggestion || '待补充'}</strong>
                                </div>
                                <div>
                                  <span>复核结论</span>
                                  <strong>{getReviewDispositionLabel(consultation.reviewDisposition)}</strong>
                                </div>
                              </div>
                            </button>
                          )
                        })}
                      </div>
                    ) : null}
                  </>
                ) : null}

                {workspaceTab === 'review' ? (
                  selectedConsultation ? (
                    <>
                      <div className="workspace-header workspace-header--tight">
                        <div>
                          <h2>当前复核动作</h2>
                          <p className="page-card__description">首屏只保留当前摘要与复核动作，详细病情按需展开查看。</p>
                        </div>
                      </div>

                      <div className="summary-list summary-list--inline">
                        <div>
                          <span>当前记录</span>
                          <strong>{selectedConsultationSummaryDate}</strong>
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
                          <span>复核状态</span>
                          <strong>{getReviewStatusLabel(selectedConsultation.reviewStatus)}</strong>
                        </div>
                      </div>

                      <div className="review-highlight-panel review-highlight-panel--compact">
                        <div>
                          <span>风险标记</span>
                          <strong>{consultationRiskFlags}</strong>
                        </div>
                        <div>
                          <span>特殊人群</span>
                          <strong>{selectedConsultation.specialPopulation || '无'}</strong>
                        </div>
                        <div>
                          <span>当前复核动作</span>
                          <strong>{currentReviewResultLabel}</strong>
                        </div>
                      </div>

                      {reviewError ? <p className="status-error">{reviewError}</p> : null}
                      {reviewSuccess ? <p className="status-success">{reviewSuccess}</p> : null}

                      <section className="doctor-review-section doctor-review-section--compact">
                        {selectedConsultation.reviewStatus === 'pending' ? (
                          <DoctorReviewForm
                            reviewDisposition={reviewDraft.reviewDisposition}
                            reviewNote={reviewDraft.reviewNote}
                            doctorLabel={user ? `${user.displayName} / ${user.department} / ${user.title}` : undefined}
                            description="先完成当前复核决定，再按需展开查看详细病情或导出报告。"
                            notePlaceholder="可补充线下判断、需继续追问的信息，或标明为何需要随访 / 转诊。"
                            submitLabel="保存复核"
                            submittingLabel="保存中…"
                            submitDisabled={!session || reviewSaving}
                            submitting={reviewSaving}
                            onSubmit={handleSubmitConsultationReview}
                            onReviewDispositionChange={(value) => updateReviewDraft('reviewDisposition', value)}
                            onReviewNoteChange={(value) => updateReviewDraft('reviewNote', value)}
                          />
                        ) : (
                          <div className="summary-note summary-note--accent">
                            <p>
                              <strong>复核结论：</strong>
                              {currentReviewResultLabel}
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
                            {selectedConsultation.chiefComplaint || '待补充主诉'}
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
                            <strong>安全提示：</strong>
                            {selectedConsultation.safetyNote || '待补充'}
                          </li>
                        </ul>
                      </details>

                      <details className="workspace-detail-group">
                        <summary>附加操作</summary>
                        <div className="page-card__actions page-card__actions--inline">
                          <button type="button" className="secondary-button" onClick={handleReplayConsultation}>
                            再次进入问诊
                          </button>
                          <button
                            type="button"
                            className="secondary-button"
                            onClick={handlePreviewConsultationPdf}
                          >
                            预览 PDF
                          </button>
                          <button
                            type="button"
                            className="secondary-button"
                            onClick={handleExportConsultationPdf}
                            disabled={exportingPdf}
                          >
                            {exportingPdf ? '导出中…' : '下载 PDF'}
                          </button>
                        </div>
                      </details>
                    </>
                  ) : (
                    <p className="page-card__description">当前患者暂无可复核的问诊快照。</p>
                  )
                ) : null}

                {workspaceTab === 'edit' ? (
                  <>
                    <div className="workspace-header workspace-header--tight">
                      <div>
                        <h2>{isCreatingPatient ? '新建患者档案' : '维护患者档案'}</h2>
                        <p className="page-card__description">按基本信息、当前病情与背景信息顺序维护，保存后即可继续时间轴或复核流程。</p>
                      </div>
                    </div>

                    <div className="summary-list summary-list--inline">
                      <div>
                        <span>当前风险</span>
                        <strong>{workspaceRiskReview.riskLevel}</strong>
                      </div>
                      <div>
                        <span>特殊人群</span>
                        <strong>{patientDraft.specialPopulation || '无'}</strong>
                      </div>
                      <div>
                        <span>命中依据</span>
                        <strong>
                          {workspaceRiskReview.detectedFlags.length > 0
                            ? workspaceRiskReview.detectedFlags.join('、')
                            : '暂未命中高危标记'}
                        </strong>
                      </div>
                      <div>
                        <span>当前建议</span>
                        <strong>{workspaceRiskReview.referralSuggestion}</strong>
                      </div>
                    </div>

                    <form className="patient-form-layout" onSubmit={handleSubmit}>
                      <section className="patient-form-section">
                        <div className="workspace-header workspace-header--tight">
                          <div>
                            <h3>基本信息</h3>
                            <p className="page-card__description">先确认身份、年龄、性别与最近就诊时间。</p>
                          </div>
                        </div>
                        <div className="intake-form-grid">
                          <label className="form-field">
                            <span>患者姓名</span>
                            <input
                              value={patientDraft.patientName}
                              onChange={(event) => updateDraft('patientName', event.target.value)}
                              placeholder="例如：张三"
                            />
                          </label>

                          <label className="form-field">
                            <span>年龄</span>
                            <input
                              value={patientDraft.age}
                              onChange={(event) => updateDraft('age', event.target.value)}
                              placeholder="例如：67"
                            />
                          </label>

                          <label className="form-field">
                            <span>性别</span>
                            <select value={patientDraft.gender} onChange={(event) => updateDraft('gender', event.target.value)}>
                              <option value="">请选择</option>
                              <option value="男">男</option>
                              <option value="女">女</option>
                            </select>
                          </label>

                          <label className="form-field">
                            <span>特殊人群</span>
                            <select
                              value={patientDraft.specialPopulation}
                              onChange={(event) => updateDraft('specialPopulation', event.target.value)}
                            >
                              <option value="">无</option>
                              <option value="儿童">儿童</option>
                              <option value="老人">老人</option>
                              <option value="孕妇">孕妇</option>
                            </select>
                          </label>

                          <label className="form-field">
                            <span>最近就诊日期</span>
                            <input
                              value={patientDraft.lastVisit}
                              onChange={(event) => updateDraft('lastVisit', event.target.value)}
                              placeholder="例如：2026-04-08"
                            />
                          </label>
                        </div>
                      </section>

                      <section className="patient-form-section">
                        <div className="workspace-header workspace-header--tight">
                          <div>
                            <h3>当前病情</h3>
                            <p className="page-card__description">主诉、现病史与生命体征会直接影响当前风险判断。</p>
                          </div>
                        </div>
                        <div className="intake-form-grid">
                          <label className="form-field form-field--full">
                            <span>主诉</span>
                            <textarea
                              value={patientDraft.chiefComplaint}
                              onChange={(event) => updateDraft('chiefComplaint', event.target.value)}
                              placeholder="例如：胸痛 2 小时，伴出汗"
                              rows={3}
                            />
                          </label>

                          <label className="form-field form-field--full">
                            <span>现病史</span>
                            <textarea
                              value={patientDraft.presentIllness}
                              onChange={(event) => updateDraft('presentIllness', event.target.value)}
                              placeholder="描述症状持续时间、是否加重、伴随症状与已采取处理"
                              rows={4}
                            />
                          </label>

                          <label className="form-field form-field--full">
                            <span>生命体征</span>
                            <textarea
                              value={patientDraft.vitalSigns}
                              onChange={(event) => updateDraft('vitalSigns', event.target.value)}
                              placeholder="例如：T 38.9℃，P 112 次/分，BP 95/60 mmHg，SpO2 91%"
                              rows={3}
                            />
                          </label>
                        </div>
                      </section>

                      <section className="patient-form-section">
                        <div className="workspace-header workspace-header--tight">
                          <div>
                            <h3>既往信息</h3>
                            <p className="page-card__description">补充病史、过敏史、用药史与慢病标签，便于后续连续查看。</p>
                          </div>
                        </div>
                        <div className="intake-form-grid">
                          <label className="form-field form-field--full">
                            <span>既往史</span>
                            <textarea
                              value={patientDraft.pastHistory}
                              onChange={(event) => updateDraft('pastHistory', event.target.value)}
                              placeholder="例如：高血压、糖尿病、冠心病等"
                              rows={3}
                            />
                          </label>

                          <label className="form-field form-field--full">
                            <span>过敏史</span>
                            <textarea
                              value={patientDraft.allergyHistory}
                              onChange={(event) => updateDraft('allergyHistory', event.target.value)}
                              placeholder="例如：青霉素过敏；无明确食物过敏"
                              rows={3}
                            />
                          </label>

                          <label className="form-field form-field--full">
                            <span>用药史</span>
                            <textarea
                              value={patientDraft.medicationHistory}
                              onChange={(event) => updateDraft('medicationHistory', event.target.value)}
                              placeholder="例如：长期服用降压药、抗凝药"
                              rows={3}
                            />
                          </label>

                          <label className="form-field form-field--full">
                            <span>慢病 / 重点标签</span>
                            <input
                              value={patientDraft.chronicTags.join('、')}
                              onChange={(event) => updateChronicTags(event.target.value)}
                              placeholder="多个标签可用顿号、逗号分隔，例如：高血压、糖尿病"
                            />
                          </label>
                        </div>
                      </section>

                      <section className="patient-form-section">
                        <div className="workspace-header workspace-header--tight">
                          <div>
                            <h3>医生备注</h3>
                            <p className="page-card__description">记录当前线下判断、需继续追问内容或后续安排。</p>
                          </div>
                        </div>
                        <div className="intake-form-grid">
                          <label className="form-field form-field--full">
                            <span>最近医生备注</span>
                            <textarea
                              value={patientDraft.lastDoctorNote}
                              onChange={(event) => updateDraft('lastDoctorNote', event.target.value)}
                              placeholder="例如：建议优先评估呼吸状态与产科风险。"
                              rows={3}
                            />
                          </label>
                        </div>
                      </section>

                      {saveError ? <p className="status-error">{saveError}</p> : null}
                      {deleteError ? <p className="status-error">{deleteError}</p> : null}

                      <div className="page-card__actions page-card__actions--inline">
                        <button type="submit" className="primary-button" disabled={saving}>
                          {saving ? '保存中…' : patientFormMode === 'create' ? '创建档案' : '保存修改'}
                        </button>
                        <button type="button" className="secondary-button" onClick={handleCreateMode}>
                          清空并新建
                        </button>
                        <button
                          type="button"
                          className="secondary-button"
                          onClick={handleDeleteSelectedPatient}
                          disabled={!selectedPatient || deleting || patientFormMode === 'create'}
                        >
                          {deleting ? '删除中…' : '删除当前档案'}
                        </button>
                      </div>
                    </form>
                  </>
                ) : null}
              </>
            ) : (
              <div className="summary-note summary-note--soft">
                <p>当前未选中患者档案，可返回患者选择页重新定位。</p>
              </div>
            )}
          </section>
        </section>
      )}
    </div>
  )
}

type PatientListItemProps = {
  patient: PatientRecord
  isSelected: boolean
  onSelect: () => void
}

function PatientListItem({ patient, isSelected, onSelect }: PatientListItemProps) {
  const patientRisk = useRiskReview(
    {
      chiefComplaint: patient.chiefComplaint,
      presentIllness: patient.presentIllness,
      specialPopulation: patient.specialPopulation,
      vitalSigns: patient.vitalSigns,
    },
    { debounceMs: 0 },
  )

  return (
    <button type="button" className={isSelected ? 'patient-item patient-item--active' : 'patient-item'} onClick={onSelect}>
      <div className="patient-item__header">
        <div>
          <strong>
            {patient.patientName} · {patient.gender || '未填'} · {patient.age || '未填'} 岁
          </strong>
          <p>
            {patient.id} · 最近就诊 {patient.lastVisit || '待补充'}
          </p>
        </div>
        <span className="module-status">{patientRisk.riskLevel}</span>
      </div>
      <p className="patient-item__complaint">{patient.chiefComplaint || '待补充主诉'}</p>
      <div className="patient-tag-list">
        {patient.chronicTags.length > 0 ? (
          patient.chronicTags.map((tag) => (
            <span key={tag} className="patient-tag">
              {tag}
            </span>
          ))
        ) : (
          <span className="patient-tag">暂无重点标签</span>
        )}
      </div>
    </button>
  )
}


function toPatientDraft(patient: PatientRecord): PatientFormState {
  return {
    patientName: patient.patientName,
    age: patient.age,
    gender: patient.gender,
    specialPopulation: patient.specialPopulation,
    chiefComplaint: patient.chiefComplaint,
    presentIllness: patient.presentIllness,
    pastHistory: patient.pastHistory,
    allergyHistory: patient.allergyHistory,
    medicationHistory: patient.medicationHistory,
    vitalSigns: patient.vitalSigns,
    chronicTags: patient.chronicTags,
    lastVisit: patient.lastVisit,
    lastDoctorNote: patient.lastDoctorNote,
  }
}

function formatConsultationDate(value: string): string {
  if (!value) {
    return '记录时间待补充'
  }

  const parsedDate = new Date(value)
  if (Number.isNaN(parsedDate.getTime())) {
    return value
  }

  return parsedDate.toLocaleString('zh-CN', {
    year: 'numeric',
    month: '2-digit',
    day: '2-digit',
    hour: '2-digit',
    minute: '2-digit',
  })
}

function getErrorMessage(error: unknown, fallbackMessage: string): string {
  if (error instanceof Error && error.message) {
    return error.message
  }

  return fallbackMessage
}

type TrendSummaryProps = {
  consultations: ConsultationRecord[]
}

function PatientTrendSummary({ consultations }: TrendSummaryProps) {
  const sorted = [...consultations].sort(
    (a, b) => new Date(a.createdAt).getTime() - new Date(b.createdAt).getTime(),
  )

  const riskLevels = sorted.map((c) => c.riskLevel || '待评估')
  const latest = sorted[sorted.length - 1]
  const oldest = sorted[0]

  const RISK_ORDER: Record<string, number> = { '高危': 3, '中危': 2, '低危': 1, '待评估': 0 }
  const latestRiskOrder = RISK_ORDER[riskLevels[riskLevels.length - 1]] ?? 0
  const oldestRiskOrder = RISK_ORDER[riskLevels[0]] ?? 0
  const riskTrend =
    latestRiskOrder > oldestRiskOrder
      ? '↑ 风险有所上升'
      : latestRiskOrder < oldestRiskOrder
        ? '↓ 风险有所下降'
        : '→ 风险维持稳定'

  const allChronicTags = Array.from(
    new Set(sorted.flatMap((c) => c.chronicTags)),
  )
  const chiefComplaints = sorted.map((c) => c.chiefComplaint).filter(Boolean)

  const reviewedCount = sorted.filter((c) => c.reviewStatus === 'reviewed').length
  const pendingCount = sorted.filter((c) => c.reviewStatus === 'pending').length

  return (
    <section className="trend-summary-section">
      <div className="workspace-header workspace-header--tight">
        <div>
          <h3>病情趋势摘要</h3>
          <p className="page-card__description">基于 {sorted.length} 次历史问诊记录的趋势分析。</p>
        </div>
      </div>
      <div className="trend-summary-grid">
        <div className="trend-summary-card">
          <span>风险变化</span>
          <strong>{riskTrend}</strong>
          <small>
            从「{oldestRiskOrder > 0 ? oldest.riskLevel : '待评估'}」到「{latestRiskOrder > 0 ? latest.riskLevel : '待评估'}」
          </small>
        </div>
        <div className="trend-summary-card">
          <span>问诊频次</span>
          <strong>{sorted.length} 次</strong>
          <small>
            首次 {formatConsultationDate(oldest.createdAt)} · 最近 {formatConsultationDate(latest.createdAt)}
          </small>
        </div>
        <div className="trend-summary-card">
          <span>复核情况</span>
          <strong>{reviewedCount} 已复核 / {pendingCount} 待复核</strong>
          <small>最近结论：{latest.referralSuggestion || '待补充'}</small>
        </div>
        <div className="trend-summary-card">
          <span>慢病标签</span>
          <strong>{allChronicTags.length > 0 ? allChronicTags.join('、') : '暂无记录'}</strong>
          <small>主诉变化：{chiefComplaints.length > 1 ? `${chiefComplaints[0]} → ${chiefComplaints[chiefComplaints.length - 1]}` : chiefComplaints[0] || '暂无'}</small>
        </div>
      </div>
    </section>
  )
}

