import { useEffect, useMemo, useState } from 'react'
import { useLocation, useNavigate } from 'react-router-dom'

import {
  createConsultation,
  createPatient,
  listPatients,
  type ConsultationCreatePayload,
  type ConsultationReplayDraft,
  type PatientRecord,
  type PatientUpsertPayload,
} from '../patients/api'
import { useRiskReview, type RiskReviewPayload, type RiskReviewViewModel } from './riskReview'
import { SmartFollowUp } from './SmartFollowUp'
import { KnowledgeGraphPanel } from '../knowledge-graph/KnowledgeGraphPanel'
import { smartParseClinicalText } from '../ner/smartParseApi'

type IntakeLocationState = {
  replayDraft?: ConsultationReplayDraft
}

type IntakeToRagDraft = {
  source: 'intake'
  autoSubmit: true
  clinicalQuestion: string
  patientContext: string
  specialPopulation: string
}

type PatientResolutionMode = 'existing' | 'create'
type IntakeAssistTab = 'risk' | 'complete' | 'followup' | 'graph' | 'next'
type IntakeStep = 'patient' | 'record'

type SaveStatus = {
  type: 'success' | 'error'
  message: string
}

type IntakeFormState = {
  patientName: string
  age: string
  gender: string
  chiefComplaint: string
  presentIllness: string
  pastHistory: string
  allergyHistory: string
  medicationHistory: string
  vitalSigns: string
  specialPopulation: string
  onset: string
  provocation: string
  quality: string
  region: string
  severity: string
  time: string
}

const initialFormState: IntakeFormState = {
  patientName: '',
  age: '',
  gender: '',
  chiefComplaint: '',
  presentIllness: '',
  pastHistory: '',
  allergyHistory: '',
  medicationHistory: '',
  vitalSigns: '',
  specialPopulation: '',
  onset: '',
  provocation: '',
  quality: '',
  region: '',
  severity: '',
  time: '',
}

export function IntakePage() {
  const location = useLocation()
  const navigate = useNavigate()
  const [formState, setFormState] = useState<IntakeFormState>(initialFormState)
  const [patientResolutionMode, setPatientResolutionMode] = useState<PatientResolutionMode>('existing')
  const [patientSearchText, setPatientSearchText] = useState('')
  const [patientOptions, setPatientOptions] = useState<PatientRecord[]>([])
  const [selectedPatientId, setSelectedPatientId] = useState('')
  const [patientSearchLoading, setPatientSearchLoading] = useState(false)
  const [patientSearchError, setPatientSearchError] = useState('')
  const [patientListPage, setPatientListPage] = useState(0)
  const [saveLoading, setSaveLoading] = useState(false)
  const [saveStatus, setSaveStatus] = useState<SaveStatus | null>(null)
  const [assistTab, setAssistTab] = useState<IntakeAssistTab>('risk')
  const [step, setStep] = useState<IntakeStep>('patient')
  const [smartParseLoading, setSmartParseLoading] = useState(false)
  const [smartParseResult, setSmartParseResult] = useState<string | null>(null)

  // 当切换到"信息完善"tab 或表单内容变化时自动触发智能解析
  useEffect(() => {
    if (assistTab === 'complete' && (formState.chiefComplaint || formState.presentIllness) && !smartParseLoading) {
      handleSmartParse()
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [assistTab, formState.chiefComplaint, formState.presentIllness])

  const replayDraft = useMemo<ConsultationReplayDraft | null>(() => {
    const state = location.state as IntakeLocationState | null
    return state?.replayDraft ?? null
  }, [location.state])

  useEffect(() => {
    if (!replayDraft) {
      return
    }

    setFormState({
      patientName: replayDraft.patientName,
      age: replayDraft.age,
      gender: replayDraft.gender,
      chiefComplaint: replayDraft.chiefComplaint,
      presentIllness: replayDraft.presentIllness,
      pastHistory: replayDraft.pastHistory,
      allergyHistory: replayDraft.allergyHistory,
      medicationHistory: replayDraft.medicationHistory,
      vitalSigns: replayDraft.vitalSigns,
      specialPopulation: replayDraft.specialPopulation,
      onset: '',
      provocation: '',
      quality: '',
      region: '',
      severity: '',
      time: '',
    })
    setPatientResolutionMode('existing')
    setPatientSearchText(replayDraft.patientName)
    setSelectedPatientId(replayDraft.patientId)
    setSaveStatus(null)
    navigate(location.pathname, { replace: true, state: null })
  }, [location.pathname, navigate, replayDraft])

  const riskPayload = useMemo<RiskReviewPayload>(
    () => ({
      chiefComplaint: formState.chiefComplaint,
      presentIllness: formState.presentIllness,
      specialPopulation: formState.specialPopulation,
      vitalSigns: formState.vitalSigns,
      pastHistory: formState.pastHistory,
      allergyHistory: formState.allergyHistory,
      medicationHistory: formState.medicationHistory,
    }),
    [formState.chiefComplaint, formState.presentIllness, formState.specialPopulation, formState.vitalSigns, formState.pastHistory, formState.allergyHistory, formState.medicationHistory],
  )

  const riskReview = useRiskReview(riskPayload)

  useEffect(() => {
    let cancelled = false
    setPatientSearchLoading(true)
    setPatientSearchError('')

    listPatients(patientSearchText)
      .then((records) => {
        if (cancelled) {
          return
        }

        setPatientOptions(records)
        setSelectedPatientId((current) => {
          if (!current) {
            return records[0]?.id ?? ''
          }

          return records.some((patient) => patient.id === current) ? current : records[0]?.id ?? ''
        })
      })
      .catch((error: unknown) => {
        if (cancelled) {
          return
        }

        setPatientOptions([])
        setSelectedPatientId('')
        setPatientSearchError(getErrorMessage(error, '无法加载患者列表，请稍后重试。'))
      })
      .finally(() => {
        if (!cancelled) {
          setPatientSearchLoading(false)
        }
      })

    return () => {
      cancelled = true
    }
  }, [patientSearchText])

  const selectedPatient = useMemo(
    () => patientOptions.find((patient) => patient.id === selectedPatientId) ?? null,
    [patientOptions, selectedPatientId],
  )

  useEffect(() => {
    if (patientResolutionMode !== 'existing' || !selectedPatient) {
      return
    }

    setFormState((current) => ({
      ...current,
      patientName: selectedPatient.patientName,
      age: selectedPatient.age,
      gender: selectedPatient.gender,
      specialPopulation: selectedPatient.specialPopulation,
      pastHistory: selectedPatient.pastHistory,
      allergyHistory: selectedPatient.allergyHistory,
      medicationHistory: selectedPatient.medicationHistory,
    }))
  }, [patientResolutionMode, selectedPatient])

  const canNavigateToRag = (formState.chiefComplaint || '').trim() !== ''
  const canSaveConsultation =
    canNavigateToRag && riskReview.state !== 'idle' && riskReview.state !== 'loading'

  function updateField<K extends keyof IntakeFormState>(field: K, value: IntakeFormState[K]) {
    setFormState((current) => ({
      ...current,
      [field]: value,
    }))
    setSaveStatus(null)
  }

  function handleNavigateToRag() {
    if (!canNavigateToRag) {
      return
    }

    setSaveStatus(null)
    navigate('/rag', {
      state: {
        intakeDraft: buildIntakeToRagDraft(formState),
      },
    })
  }

  async function handleSaveConsultationSnapshot() {
    if (!canSaveConsultation) {
      return
    }

    if (patientResolutionMode === 'existing' && !selectedPatientId) {
      setSaveStatus({
        type: 'error',
        message: '请先明确选择患者归属后再保存，避免将问诊快照挂错患者。',
      })
      return
    }

    if (patientResolutionMode === 'create' && (formState.patientName || '').trim() === '') {
      setSaveStatus({
        type: 'error',
        message: '基于当前录入新建患者时，请先补充患者姓名，避免生成难以识别的档案。',
      })
      return
    }

    setSaveLoading(true)
    setSaveStatus(null)

    try {
      const patientId =
        patientResolutionMode === 'existing'
          ? selectedPatientId
          : (await createPatient(toPatientPayload(formState))).id

      await createConsultation(patientId, toConsultationPayload(formState, riskReview))

      if (patientResolutionMode === 'create') {
        setPatientResolutionMode('existing')
        setPatientSearchText(formState.patientName)
        setSelectedPatientId(patientId)
      }

      navigate(`/patients?selectedPatientId=${encodeURIComponent(patientId)}`)
    } catch (error: unknown) {
      setSaveStatus({
        type: 'error',
        message: getErrorMessage(error, '保存患者问诊记录失败，请稍后重试。'),
      })
    } finally {
      setSaveLoading(false)
    }
  }

  async function handleSmartParse() {
    if (!formState.chiefComplaint && !formState.presentIllness) {
      setSmartParseResult('请先填写主诉或现病史')
      return
    }

    setSmartParseLoading(true)
    setSmartParseResult(null)

    try {
      const result = await smartParseClinicalText({
        chief_complaint: formState.chiefComplaint,
        present_illness: formState.presentIllness,
      })

      // 自动填充 OPQRST 字段
      setFormState((prev) => ({
        ...prev,
        onset: result.onset || prev.onset,
        provocation: result.provocation || prev.provocation,
        quality: result.quality || prev.quality,
        region: result.region || prev.region,
        severity: result.severity || prev.severity,
        time: result.time || prev.time,
      }))

      setSmartParseResult(result.summary)
    } catch (error: unknown) {
      setSmartParseResult(getErrorMessage(error, 'AI 解析失败，请稍后重试'))
    } finally {
      setSmartParseLoading(false)
    }
  }

  const shouldShowWarning = riskReview.detectedFlags.length > 0 || riskReview.isSpecialPopulation

  return (
    <div className="page-stack">
      {shouldShowWarning ? (
        <section className="intake-alert intake-alert--warning">
          <div>
            <h3>请优先评估当前高风险情况</h3>
            <p>
              {riskReview.detectedFlags.length > 0
                ? `当前已命中：${riskReview.detectedFlags.join('、')}。`
                : '当前患者属于特殊人群。'}
              建议优先由医生进一步评估，必要时进入风险筛查或转诊流程。
            </p>
          </div>
        </section>
      ) : null}

      <section className="section-block intake-layout editorial-split">
        <div className="intake-main">
          <section className="page-card patient-resolution-card">
            <div className="summary-list summary-list--inline summary-list--flat">
              <div>
                <span>当前步骤</span>
                <strong>{step === 'patient' ? '选择患者' : '录入问诊'}</strong>
              </div>
              <div>
                <span>当前对象</span>
                <strong>
                  {selectedPatient
                    ? `${selectedPatient.patientName || '未命名患者'} / ${selectedPatient.id}`
                    : patientResolutionMode === 'create'
                      ? '新建患者档案'
                      : '未选择患者'}
                </strong>
              </div>
              <div>
                <span>主操作</span>
                <strong>{step === 'patient' ? '确认患者归属' : '保存问诊记录'}</strong>
              </div>
            </div>

            <div className="workspace-tabs">
              <button
                type="button"
                className={step === 'patient' ? 'workspace-tab workspace-tab--active' : 'workspace-tab'}
                onClick={() => setStep('patient')}
              >
                1. 选择患者
              </button>
              <button
                type="button"
                className={step === 'record' ? 'workspace-tab workspace-tab--active' : 'workspace-tab'}
                onClick={() => setStep('record')}
              >
                2. 录入问诊
              </button>
            </div>

            {step === 'patient' ? (
              <>
                <div className="workspace-header">
                  <div>
                    <h2>患者归属</h2>
                    <p className="page-card__description">先确认当前内容归属到已有患者，或基于当前录入新建患者。</p>
                  </div>
                </div>

                {replayDraft ? (
                  <div className="summary-note summary-note--soft">
                    <p>已载入 {replayDraft.patientName || '该患者'} 的历史问诊内容，可在当前页面继续补充后再次保存。</p>
                  </div>
                ) : null}

                <div className="workspace-tabs">
                  <button
                    type="button"
                    className={patientResolutionMode === 'existing' ? 'workspace-tab workspace-tab--active' : 'workspace-tab'}
                    onClick={() => {
                      setPatientResolutionMode('existing')
                      setSaveStatus(null)
                    }}
                    disabled={patientResolutionMode === 'existing'}
                  >
                    选择已有患者
                  </button>
                  <button
                    type="button"
                    className={patientResolutionMode === 'create' ? 'workspace-tab workspace-tab--active' : 'workspace-tab'}
                    onClick={() => {
                      setPatientResolutionMode('create')
                      setSaveStatus(null)
                    }}
                    disabled={patientResolutionMode === 'create'}
                  >
                    新建患者档案
                  </button>
                </div>

                {patientResolutionMode === 'existing' ? (
                  <div className="patient-resolution-panel">
                    <label className="form-field form-field--full">
                      <span>搜索患者</span>
                      <input
                        value={patientSearchText}
                        onChange={(event) => {
                          setPatientSearchText(event.target.value)
                          setPatientListPage(0)
                          setSaveStatus(null)
                        }}
                        placeholder="输入患者编号或姓名"
                      />
                    </label>

                    {patientSearchLoading ? <p className="page-card__description">患者列表加载中…</p> : null}
                    {!patientSearchLoading && patientSearchError ? <p className="status-error">{patientSearchError}</p> : null}
                    {!patientSearchLoading && !patientSearchError && patientOptions.length === 0 ? (
                      <p className="page-card__description">当前没有匹配的患者，请切换为新建档案。</p>
                    ) : null}

                    {!patientSearchLoading && !patientSearchError && patientOptions.length > 0 ? (() => {
                      const PAGE_SIZE = 10
                      const totalPages = Math.ceil(patientOptions.length / PAGE_SIZE)
                      const paginated = patientOptions.slice(patientListPage * PAGE_SIZE, (patientListPage + 1) * PAGE_SIZE)
                      return (
                        <>
                          <div className="patients-list">
                            {paginated.map((patient) => (
                              <button
                                key={patient.id}
                                type="button"
                                className={`patient-item ${patient.id === selectedPatientId ? 'patient-item--active' : ''}`}
                                onClick={() => {
                                  setSelectedPatientId(patient.id)
                                  setSaveStatus(null)
                                }}
                              >
                                <div className="patient-item__header">
                                  <div>
                                    <strong>
                                      {patient.patientName || '未命名患者'} / {patient.id}
                                    </strong>
                                    <p>
                                      {patient.gender || '未填'} / {patient.age || '未填'} 岁 / {patient.specialPopulation || '无特殊人群'}
                                    </p>
                                  </div>
                                </div>
                                <p className="patient-item__complaint">{patient.chiefComplaint || '待补充主诉'}</p>
                              </button>
                            ))}
                          </div>
                          {totalPages > 1 && (
                            <div className="pagination-controls">
                              <div className="pagination-compact">
                                <button type="button" className="pagination-nav-btn" onClick={() => setPatientListPage((p) => Math.max(0, p - 1))} disabled={patientListPage === 0}>{'<'}</button>
                                <span className="pagination-total">{patientListPage + 1}/{totalPages}页</span>
                                <button type="button" className="pagination-nav-btn" onClick={() => setPatientListPage((p) => Math.min(totalPages - 1, p + 1))} disabled={patientListPage >= totalPages - 1}>{'>'}</button>
                              </div>
                            </div>
                          )}
                        </>
                      )
                    })() : null}

                    {selectedPatient ? (
                      <div className="summary-note summary-note--soft">
                        <p>
                          <strong>当前归属：</strong>
                          {selectedPatient.patientName || '未命名患者'} / {selectedPatient.id}
                        </p>
                        <p>已自动带入该患者较稳定的基础信息，可继续进入问诊录入。</p>
                      </div>
                    ) : null}
                  </div>
                ) : (
                  <div className="summary-note summary-note--soft">
                    <p>将基于当前录入的信息创建基础患者档案，后续可在患者页面继续完善。</p>
                  </div>
                )}

                <div className="page-card__actions page-card__actions--inline">
                  <button
                    type="button"
                    className="primary-button"
                    onClick={() => setStep('record')}
                    disabled={patientResolutionMode === 'existing' && !selectedPatientId}
                  >
                    进入问诊录入
                  </button>
                </div>
              </>
            ) : (
              <>
                <div className="workspace-header workspace-header--tight">
                  <div>
                    <h2>问诊内容</h2>
                    <p className="page-card__description">记录当前主诉、现病史和生命体征，完成后保存问诊记录。</p>
                  </div>
                </div>

                <div className="page-card__actions page-card__actions--inline">
                  <button type="button" className="secondary-button" onClick={() => setStep('patient')}>
                    返回患者归属
                  </button>
                </div>

                <div className="intake-form-grid">
                  <label className="form-field">
                    <span>患者姓名</span>
                    <input
                      value={formState.patientName}
                      onChange={(event) => updateField('patientName', event.target.value)}
                      placeholder="例如：张三"
                    />
                  </label>

                  <label className="form-field">
                    <span>年龄</span>
                    <input
                      value={formState.age}
                      onChange={(event) => updateField('age', event.target.value)}
                      placeholder="例如：67"
                    />
                  </label>

                  <label className="form-field">
                    <span>性别</span>
                    <select value={formState.gender} onChange={(event) => updateField('gender', event.target.value)}>
                      <option value="">请选择</option>
                      <option value="男">男</option>
                      <option value="女">女</option>
                    </select>
                  </label>

                  <label className="form-field">
                    <span>特殊人群</span>
                    <select
                      value={formState.specialPopulation}
                      onChange={(event) => updateField('specialPopulation', event.target.value)}
                    >
                      <option value="">无</option>
                      <option value="儿童">儿童</option>
                      <option value="老人">老人</option>
                      <option value="孕妇">孕妇</option>
                    </select>
                  </label>

                  <label className="form-field form-field--full">
                    <span>主诉</span>
                    <textarea
                      value={formState.chiefComplaint}
                      onChange={(event) => updateField('chiefComplaint', event.target.value)}
                      placeholder="例如：胸痛 2 小时，伴出汗"
                      rows={3}
                    />
                  </label>

                  <label className="form-field form-field--full">
                    <span>现病史</span>
                    <textarea
                      value={formState.presentIllness}
                      onChange={(event) => updateField('presentIllness', event.target.value)}
                      placeholder="描述起病时间、症状演变、伴随症状与既往处理情况"
                      rows={4}
                    />
                  </label>

                  <label className="form-field form-field--full">
                    <span>既往史</span>
                    <textarea
                      value={formState.pastHistory}
                      onChange={(event) => updateField('pastHistory', event.target.value)}
                      placeholder="例如：高血压、糖尿病、冠心病等"
                      rows={3}
                    />
                  </label>

                  <label className="form-field form-field--full">
                    <span>过敏史</span>
                    <textarea
                      value={formState.allergyHistory}
                      onChange={(event) => updateField('allergyHistory', event.target.value)}
                      placeholder="例如：青霉素过敏；无明确食物过敏"
                      rows={3}
                    />
                  </label>

                  <label className="form-field form-field--full">
                    <span>用药史</span>
                    <textarea
                      value={formState.medicationHistory}
                      onChange={(event) => updateField('medicationHistory', event.target.value)}
                      placeholder="例如：长期服用降压药、抗凝药"
                      rows={3}
                    />
                  </label>

                  <label className="form-field form-field--full">
                    <span>生命体征</span>
                    <textarea
                      value={formState.vitalSigns}
                      onChange={(event) => updateField('vitalSigns', event.target.value)}
                      placeholder="例如：T 38.9℃，P 112 次/分，BP 95/60 mmHg，SpO2 91%"
                      rows={3}
                    />
                  </label>
                </div>

                <div className="page-card__actions page-card__actions--inline">
                  <button
                    type="button"
                    className="primary-button"
                    onClick={handleSaveConsultationSnapshot}
                    disabled={!canSaveConsultation || saveLoading}
                  >
                    {saveLoading ? '保存中…' : '保存问诊记录'}
                  </button>
                </div>

                {!canSaveConsultation && riskReview.state === 'loading' ? (
                  <p className="page-card__description">风险摘要同步中，完成后即可保存。</p>
                ) : null}
                {!canSaveConsultation && riskReview.state === 'idle' ? (
                  <p className="page-card__description">请先补充主诉，再保存问诊记录。</p>
                ) : null}
                {saveStatus ? <p className={saveStatus.type === 'error' ? 'status-error' : 'status-success'}>{saveStatus.message}</p> : null}
              </>
            )}
          </section>
        </div>

        <aside className="intake-sidepanel">
          <section className="page-card page-card--quiet">
            <div className="summary-list summary-list--inline summary-list--flat">
              <div>
                <span>风险等级</span>
                <strong>{riskReview.riskLevel}</strong>
              </div>
              <div>
                <span>当前对象</span>
                <strong>{selectedPatient ? selectedPatient.patientName || selectedPatient.id : patientResolutionMode === 'create' ? '新建档案' : '未选择患者'}</strong>
              </div>
              <div>
                <span>主操作</span>
                <strong>{step === 'patient' ? '确认患者归属' : '保存问诊记录'}</strong>
              </div>
            </div>

            <div className="workspace-tabs">
              <button
                type="button"
                className={assistTab === 'risk' ? 'workspace-tab workspace-tab--active' : 'workspace-tab'}
                onClick={() => setAssistTab('risk')}
              >
                风险摘要
              </button>
              <button
                type="button"
                className={assistTab === 'complete' ? 'workspace-tab workspace-tab--active' : 'workspace-tab'}
                onClick={() => setAssistTab('complete')}
              >
                信息完善
              </button>
              <button
                type="button"
                className={assistTab === 'followup' ? 'workspace-tab workspace-tab--active' : 'workspace-tab'}
                onClick={() => setAssistTab('followup')}
              >
                智能追问
              </button>
              <button
                type="button"
                className={assistTab === 'graph' ? 'workspace-tab workspace-tab--active' : 'workspace-tab'}
                onClick={() => setAssistTab('graph')}
              >
                知识图谱
              </button>
              <button
                type="button"
                className={assistTab === 'next' ? 'workspace-tab workspace-tab--active' : 'workspace-tab'}
                onClick={() => setAssistTab('next')}
              >
                下一步
              </button>
            </div>

            {assistTab === 'risk' ? (
              <>
                <div className="workspace-header workspace-header--tight">
                  <div>
                    <h2>风险摘要</h2>
                    <p className="page-card__description">查看当前录入内容对应的风险提示。</p>
                  </div>
                </div>

                <div className="summary-note">
                  <p>
                    <strong>评估状态：</strong>
                    {riskReview.statusText}
                    {riskReview.errorMessage ? `；${riskReview.errorMessage}` : ''}
                  </p>
                  <p>
                    <strong>转诊建议：</strong>
                    {riskReview.referralSuggestion}
                  </p>
                  <p>
                    <strong>安全提示：</strong>
                    {riskReview.safetyNote}
                  </p>
                </div>
              </>
            ) : null}

            {assistTab === 'complete' ? (
              <>
                <div className="workspace-header workspace-header--tight">
                  <div>
                    <h2>信息完善</h2>
                    <p className="page-card__description">AI 自动解析并补全 OPQRST 信息，帮助完善病史记录。</p>
                  </div>
                </div>

                {smartParseLoading ? (
                  <div className="summary-note">
                    <p>AI 正在解析病史信息...</p>
                  </div>
                ) : null}

                {smartParseResult && !smartParseLoading ? (
                  <div className={`summary-note ${smartParseResult.includes('失败') ? 'summary-note--error' : 'summary-note--success'}`}>
                    <p>{smartParseResult}</p>
                  </div>
                ) : null}

                <div style={{
                  display: 'grid',
                  gridTemplateColumns: 'repeat(2, 1fr)',
                  gap: '0.75rem',
                  marginTop: '1rem'
                }}>
                  <div className="form-field">
                    <label style={{ fontSize: '0.875rem', fontWeight: 500, color: '#666', marginBottom: '0.5rem', display: 'block' }}>
                      发作时间 (O)
                    </label>
                    <input
                      value={formState.onset}
                      onChange={(event) => updateField('onset', event.target.value)}
                      placeholder="例如：早上7点"
                      style={{ width: '100%' }}
                    />
                  </div>

                  <div className="form-field">
                    <label style={{ fontSize: '0.875rem', fontWeight: 500, color: '#666', marginBottom: '0.5rem', display: 'block' }}>
                      诱发/缓解因素 (P)
                    </label>
                    <input
                      value={formState.provocation}
                      onChange={(event) => updateField('provocation', event.target.value)}
                      placeholder="例如：活动时加重"
                      style={{ width: '100%' }}
                    />
                  </div>

                  <div className="form-field">
                    <label style={{ fontSize: '0.875rem', fontWeight: 500, color: '#666', marginBottom: '0.5rem', display: 'block' }}>
                      性质 (Q)
                    </label>
                    <input
                      value={formState.quality}
                      onChange={(event) => updateField('quality', event.target.value)}
                      placeholder="例如：压榨性疼痛"
                      style={{ width: '100%' }}
                    />
                  </div>

                  <div className="form-field">
                    <label style={{ fontSize: '0.875rem', fontWeight: 500, color: '#666', marginBottom: '0.5rem', display: 'block' }}>
                      部位/放射 (R)
                    </label>
                    <input
                      value={formState.region}
                      onChange={(event) => updateField('region', event.target.value)}
                      placeholder="例如：胸骨后"
                      style={{ width: '100%' }}
                    />
                  </div>

                  <div className="form-field">
                    <label style={{ fontSize: '0.875rem', fontWeight: 500, color: '#666', marginBottom: '0.5rem', display: 'block' }}>
                      严重程度 (S)
                    </label>
                    <input
                      value={formState.severity}
                      onChange={(event) => updateField('severity', event.target.value)}
                      placeholder="例如：8/10分"
                      style={{ width: '100%' }}
                    />
                  </div>

                  <div className="form-field">
                    <label style={{ fontSize: '0.875rem', fontWeight: 500, color: '#666', marginBottom: '0.5rem', display: 'block' }}>
                      持续时间/频率 (T)
                    </label>
                    <input
                      value={formState.time}
                      onChange={(event) => updateField('time', event.target.value)}
                      placeholder="例如：持续2小时"
                      style={{ width: '100%' }}
                    />
                  </div>
                </div>
              </>
            ) : null}

            {assistTab === 'followup' ? (
              <>
                <div className="workspace-header workspace-header--tight">
                  <div>
                    <h2>智能追问</h2>
                    <p className="page-card__description">优先确认当前最值得继续追问的内容。</p>
                  </div>
                </div>

                <SmartFollowUp
                  formState={{
                    chiefComplaint: formState.chiefComplaint,
                    presentIllness: formState.presentIllness,
                    onset: formState.onset,
                    provocation: formState.provocation,
                    quality: formState.quality,
                    region: formState.region,
                    severity: formState.severity,
                    time: formState.time,
                  }}
                  onFieldUpdate={(field: string, value: string) => {
                    setFormState((prev) => ({ ...prev, [field]: value }))
                  }}
                />
              </>
            ) : null}

            {assistTab === 'graph' ? (
              <>
                <div className="workspace-header workspace-header--tight">
                  <div>
                    <h2>知识图谱</h2>
                    <p className="page-card__description">可视化展示医疗实体之间的关系。</p>
                  </div>
                </div>

                <KnowledgeGraphPanel text={`${formState.chiefComplaint}\n${formState.presentIllness}`} />
              </>
            ) : null}

            {assistTab === 'next' ? (
              <>
                <div className="workspace-header workspace-header--tight">
                  <div>
                    <h2>下一步</h2>
                    <p className="page-card__description">如需继续查看相关依据，可将当前内容带入依据页面。</p>
                  </div>
                </div>

                <div className="page-card__actions">
                  <button type="button" className="secondary-button" onClick={handleNavigateToRag} disabled={!canNavigateToRag}>
                    查看临床依据
                  </button>
                </div>

                {!canNavigateToRag ? <p className="page-card__description">请先补充主诉，再继续查看相关依据。</p> : null}
              </>
            ) : null}
          </section>
        </aside>
      </section>
    </div>
  )
}

function toPatientPayload(formState: IntakeFormState): PatientUpsertPayload {
  return {
    patientName: formState.patientName,
    age: formState.age,
    gender: formState.gender,
    specialPopulation: formState.specialPopulation,
    chiefComplaint: formState.chiefComplaint,
    presentIllness: formState.presentIllness,
    pastHistory: formState.pastHistory,
    allergyHistory: formState.allergyHistory,
    medicationHistory: formState.medicationHistory,
    vitalSigns: formState.vitalSigns,
    chronicTags: [],
    lastVisit: '',
    lastDoctorNote: '',
  }
}

function toConsultationPayload(
  formState: IntakeFormState,
  riskReview: RiskReviewViewModel,
): ConsultationCreatePayload {
  return {
    ageSnapshot: formState.age,
    genderSnapshot: formState.gender,
    specialPopulation: formState.specialPopulation,
    chiefComplaint: formState.chiefComplaint,
    presentIllness: formState.presentIllness,
    pastHistory: formState.pastHistory,
    allergyHistory: formState.allergyHistory,
    medicationHistory: formState.medicationHistory,
    vitalSigns: formState.vitalSigns,
    chronicTags: [],
    doctorNote: '',
    visitDate: '',
    riskLevel: riskReview.riskLevel,
    detectedFlags: riskReview.detectedFlags,
    referralSuggestion: riskReview.referralSuggestion,
    safetyNote: riskReview.safetyNote,
    disclaimer: riskReview.disclaimer,
  }
}

function buildIntakeToRagDraft(formState: IntakeFormState): IntakeToRagDraft {
  const patientSummaryParts = [(formState.patientName || '').trim(), (formState.age || '').trim() ? `${(formState.age || '').trim()}岁` : '', (formState.gender || '').trim()]
    .filter(Boolean)
    .join('，')

  const patientContext = [
    patientSummaryParts ? `患者信息：${patientSummaryParts}` : '',
    (formState.chiefComplaint || '').trim() ? `主诉：${(formState.chiefComplaint || '').trim()}` : '',
    (formState.presentIllness || '').trim() ? `现病史：${(formState.presentIllness || '').trim()}` : '',
    (formState.pastHistory || '').trim() ? `既往史：${(formState.pastHistory || '').trim()}` : '',
    (formState.allergyHistory || '').trim() ? `过敏史：${(formState.allergyHistory || '').trim()}` : '',
    (formState.medicationHistory || '').trim() ? `用药史：${(formState.medicationHistory || '').trim()}` : '',
    (formState.vitalSigns || '').trim() ? `生命体征：${(formState.vitalSigns || '').trim()}` : '',
  ]
    .filter(Boolean)
    .join('；')

  const specialPopulation = (formState.specialPopulation || '').trim()
  const chiefComplaint = (formState.chiefComplaint || '').trim()
  const clinicalQuestion = specialPopulation
    ? `针对${specialPopulation}患者”${chiefComplaint}”，基层首诊应重点关注哪些风险点、鉴别方向、必要检查与转诊信号？`
    : `针对”${chiefComplaint}”，基层首诊应重点关注哪些风险点、鉴别方向、必要检查与转诊信号？`

  return {
    source: 'intake',
    autoSubmit: true,
    clinicalQuestion,
    patientContext,
    specialPopulation,
  }
}

function getErrorMessage(error: unknown, fallbackMessage: string): string {
  if (error instanceof Error && error.message) {
    return error.message
  }

  return fallbackMessage
}
