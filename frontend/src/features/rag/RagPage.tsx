import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import { Link, useLocation, useNavigate } from 'react-router-dom'

import { API_BASE_URL } from '../../shared/config/api'
import { postJson } from '../../shared/lib/http'
import { streamRagQuery } from '../../shared/lib/streaming'
import { useAuth } from '../auth/auth'
import './streaming.css'

type LoadState = 'idle' | 'loading' | 'streaming' | 'success' | 'error'

type RagCitation = {
  topic: string
  source_title: string | null
  source_kind: string
  page_number: number
  section_title: string | null
  snippet: string
  relevance_reason: string
}

type RagQueryResponse = {
  status: 'ok' | 'insufficient_evidence'
  summary: string
  grounded_answer: string
  answer_model: string
  used_model_fallback: boolean
  matched_topics: string[]
  citations: RagCitation[]
  safety_note: string
  disclaimer: string
}

type DiagnosticCandidate = {
  name: string
  reason: string
  source_refs?: number[]
}

type ImmediateReferral = {
  recommended: boolean
  reason: string
  source_refs?: number[]
}

type DiagnosticCardResponse = {
  status: 'ok' | 'insufficient_evidence'
  chief_complaint_summary: string
  symptoms_and_signs: string[]
  risk_level: string
  suspected_conditions_top3: DiagnosticCandidate[]
  recommended_checks: string[]
  recommended_checks_refs?: number[][]
  initial_disposition: string[]
  initial_disposition_refs?: number[][]
  immediate_referral: ImmediateReferral
  references: RagCitation[]
  safety_note: string
  answer_model: string
  used_model_fallback: boolean
  disclaimer: string
}

type RagFormState = {
  clinicalQuestion: string
  patientContext: string
  specialPopulation: string
}

type IntakeToRagDraft = {
  source: 'intake'
  autoSubmit: boolean
  clinicalQuestion: string
  patientContext: string
  specialPopulation: string
  riskLevel: string
  riskSummary: string
  dispositionLevel: string
}

type RagLocationState = {
  intakeDraft?: IntakeToRagDraft
}

type CitationExpandState = Record<string, boolean>

type CitationGroup = {
  key: string
  sourceTitle: string
  contextLabel: string
  citations: RagCitation[]
}

const initialFormState: RagFormState = {
  clinicalQuestion: '',
  patientContext: '',
  specialPopulation: '',
}

export function RagPage() {
  const { can } = useAuth()
  const canReadLibrary = can('rag.library.read')
  const location = useLocation()
  const navigate = useNavigate()
  const intakeDraft = useMemo<IntakeToRagDraft | null>(() => {
    const state = location.state as RagLocationState | null
    return state?.intakeDraft ?? null
  }, [location.state])

  const [formState, setFormState] = useState<RagFormState>(() =>
    intakeDraft
      ? {
          clinicalQuestion: intakeDraft.clinicalQuestion,
          patientContext: intakeDraft.patientContext,
          specialPopulation: intakeDraft.specialPopulation,
        }
      : initialFormState,
  )
  const [loadState, setLoadState] = useState<LoadState>('idle')
  const [result, setResult] = useState<RagQueryResponse | null>(null)
  const [error, setError] = useState('')
  const [streamedContent, setStreamedContent] = useState('') // 流式内容
  const [isStreaming, setIsStreaming] = useState(false) // 是否正在流式输出
  const [diagnosticLoadState, setDiagnosticLoadState] = useState<LoadState>('idle')
  const [diagnosticCard, setDiagnosticCard] = useState<DiagnosticCardResponse | null>(null)
  const [diagnosticError, setDiagnosticError] = useState('')
  const [prefilledFromIntake] = useState(() => intakeDraft !== null)
  const [intakeContext] = useState<IntakeToRagDraft | null>(intakeDraft)
  const [expandedCitations, setExpandedCitations] = useState<CitationExpandState>({})
  const hasAutoSubmittedDraftRef = useRef(false)

  const queryPreview = useMemo(() => {
    return [formState.clinicalQuestion, formState.patientContext, formState.specialPopulation]
      .filter(Boolean)
      .join(' / ')
  }, [formState.clinicalQuestion, formState.patientContext, formState.specialPopulation])

  const candidateSummary = useMemo(() => {
    if (!diagnosticCard) {
      return '待生成后展示'
    }

    if (!diagnosticCard.suspected_conditions_top3.length) {
      return '证据不足，暂不展示'
    }

    return diagnosticCard.suspected_conditions_top3.map((candidate) => candidate.name).join('、')
  }, [diagnosticCard])

  const isSubmitting = loadState === 'loading' || loadState === 'streaming' || diagnosticLoadState === 'loading'
  const evidenceStatusLabel =
    loadState === 'idle'
      ? '待检索'
      : loadState === 'loading' || loadState === 'streaming'
        ? '检索中'
        : loadState === 'error'
          ? '检索失败'
          : result?.status === 'ok'
            ? '已返回依据'
            : '依据不足'
  const diagnosticStatusLabel =
    diagnosticLoadState === 'idle'
      ? '待生成'
      : diagnosticLoadState === 'loading'
        ? '生成中'
        : diagnosticLoadState === 'error'
          ? '生成失败'
          : diagnosticCard?.status === 'ok'
            ? '已生成'
            : '依据不足'
  const currentRiskLevel =
    intakeContext?.riskLevel ||
    diagnosticCard?.risk_level ||
    (diagnosticLoadState === 'loading'
      ? '整理中'
      : result?.status === 'insufficient_evidence'
        ? '证据不足'
        : '待生成后展示')
  const currentDispositionLevel = intakeContext?.dispositionLevel || deriveDispositionLevel(diagnosticCard, result)
  const immediateReferralLabel = diagnosticCard
    ? diagnosticCard.immediate_referral.recommended
      ? '建议立即转诊'
      : '暂无立即转诊提示'
    : currentDispositionLevel === 'immediate_referral'
      ? '建议立即转诊'
      : '待生成后展示'
  const immediateReferralSummary = diagnosticCard
    ? diagnosticCard.immediate_referral.recommended
      ? `建议立即转诊 · ${diagnosticCard.immediate_referral.reason || '请尽快进一步评估'}`
      : diagnosticCard.immediate_referral.reason || '暂无立即转诊提示'
    : intakeContext?.dispositionLevel === 'immediate_referral'
      ? '问诊入口已提示高风险，请优先核对是否需要立即转诊。'
      : '待生成后展示'
  const currentEvidenceAction = !formState.clinicalQuestion.trim()
    ? '先输入当前临床问题'
    : isSubmitting
      ? '正在整理当前依据'
      : diagnosticCard
        ? diagnosticCard.immediate_referral.recommended
          ? '优先确认是否需要立即转诊'
          : '结合依据确认检查与处置'
        : result
          ? '继续查看辅助判断与参考来源'
          : '提交问题并开始检索'
  const matchedTopicsLabel = result?.matched_topics.length ? result.matched_topics.join('、') : '待检索后展示'
  const evidenceCitations = useMemo(
    () => result?.citations ?? diagnosticCard?.references ?? [],
    [diagnosticCard?.references, result?.citations],
  )
  const groupedEvidenceCitations = useMemo(() => groupCitationsBySource(evidenceCitations), [evidenceCitations])
  const currentRiskSummary = intakeContext?.riskSummary || result?.summary || '检索后将在这里汇总当前病例的依据重点。'

  const submitQuery = useCallback(async (nextFormState: RagFormState) => {
    if (!nextFormState.clinicalQuestion.trim()) {
      setLoadState('error')
      setError('请先输入需要检索的临床问题。')
      setResult(null)
      setDiagnosticCard(null)
      setDiagnosticError('')
      setDiagnosticLoadState('idle')
      setExpandedCitations({})
      return
    }

    const payload = {
      clinical_question: nextFormState.clinicalQuestion,
      patient_context: nextFormState.patientContext,
      special_population: nextFormState.specialPopulation,
    }

    try {
      setLoadState('streaming')
      setIsStreaming(true)
      setError('')
      setResult(null)
      setStreamedContent('')
      setDiagnosticCard(null)
      setDiagnosticError('')
      setDiagnosticLoadState('idle')
      setExpandedCitations({})

      // 临时存储流式数据
      let tempCitations: any[] = []
      let tempTopics: string[] = []
      let tempStatus = 'ok'
      let tempSummary = ''
      let tempAnswer = ''
      let tempSafetyNote = ''

      // 使用流式查询
      await streamRagQuery(
        payload,
        {
          onStart: (message) => {
            console.log('Stream started:', message)
          },
          onProgress: (message) => {
            console.log('Progress:', message)
          },
          onCitations: (data) => {
            tempCitations = data.citations
            tempTopics = data.topics
            console.log('Citations received:', data.count)
          },
          onSummary: (data) => {
            tempStatus = data.status
            tempSummary = data.summary
          },
          onAnswerStart: (message) => {
            console.log('Answer generation started:', message)
          },
          onAnswerChunk: (content) => {
            tempAnswer += content
            setStreamedContent(tempAnswer)
          },
          onSafetyNote: (content) => {
            tempSafetyNote = content
          },
          onDone: () => {
            // 构建完整的结果对象
            const ragData: RagQueryResponse = {
              status: tempStatus as any,
              summary: tempSummary,
              grounded_answer: tempAnswer,
              answer_model: 'deepseek-chat',
              used_model_fallback: false,
              matched_topics: tempTopics,
              citations: tempCitations,
              safety_note: tempSafetyNote,
              disclaimer: '仅供辅助参考，不替代医生判断、正式诊断、处方与转诊决策。',
            }

            setResult(ragData)
            setLoadState('success')
            setIsStreaming(false)

            // 继续生成诊断卡片
            generateDiagnosticCard(payload, ragData)
          },
          onError: (message) => {
            setError(message)
            setLoadState('error')
            setIsStreaming(false)
          },
        },
        API_BASE_URL,
        (() => {
          const sessionStr = localStorage.getItem('huizhen-ai.auth-session')
          if (!sessionStr) return ''
          try {
            const session = JSON.parse(sessionStr)
            return session.accessToken || ''
          } catch {
            return ''
          }
        })()
      )
    } catch (err) {
      setResult(null)
      setError(err instanceof Error ? err.message : 'Unknown error')
      setLoadState('error')
      setIsStreaming(false)
      setDiagnosticCard(null)
      setDiagnosticError('')
      setDiagnosticLoadState('idle')
    }
  }, [])

  // 生成诊断卡片的辅助函数
  async function generateDiagnosticCard(payload: any, ragData: RagQueryResponse) {
    try {
      setDiagnosticLoadState('loading')

      const diagnosticPayload = {
        ...payload,
        evidence_context: {
          status: ragData.status,
          matched_topics: ragData.matched_topics,
          citations: ragData.citations,
          safety_note: ragData.safety_note,
          answer_model: ragData.answer_model,
          used_model_fallback: ragData.used_model_fallback,
        },
      }

      const cardData = await postJson<DiagnosticCardResponse, typeof diagnosticPayload>(
        `${API_BASE_URL}/diagnostic-card/generate`,
        diagnosticPayload,
      )

      setDiagnosticCard(cardData)
      setDiagnosticLoadState('success')
    } catch (err) {
      setDiagnosticCard(null)
      setDiagnosticError(err instanceof Error ? err.message : 'Unknown error')
      setDiagnosticLoadState('error')
    }
  }

  useEffect(() => {
    if (!intakeDraft?.autoSubmit || hasAutoSubmittedDraftRef.current) {
      return
    }

    hasAutoSubmittedDraftRef.current = true
    // eslint-disable-next-line react-hooks/set-state-in-effect
    void submitQuery({
      clinicalQuestion: intakeDraft.clinicalQuestion,
      patientContext: intakeDraft.patientContext,
      specialPopulation: intakeDraft.specialPopulation,
    })

    navigate(location.pathname, { replace: true, state: null })
  }, [intakeDraft, location.pathname, navigate, submitQuery])

  function updateField<K extends keyof RagFormState>(field: K, value: RagFormState[K]) {
    setFormState((current) => ({
      ...current,
      [field]: value,
    }))
  }

  async function handleSubmit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault()
    await submitQuery(formState)
  }

  return (
    <div className="page-stack page-stack--compact">
      <section className="hero-section">
        <div className="editorial-header">
          <span className="editorial-kicker">临床依据</span>
          <h2 className="dashboard-title">围绕当前病例查看依据、辅助判断与来源片段</h2>
          <p className="hero-copy">先识别风险，再检索与当前问题直接相关的可溯源依据。</p>
        </div>
      </section>

      <section className="section-block intake-layout editorial-split">
        <div className="intake-main">
          <section className="page-card">
            <div className="workspace-header">
              <div>
                <h2>当前病例问题</h2>
                <p className="page-card__description">围绕当前主诉、背景与特殊人群检索相关指南依据。</p>
              </div>
              {canReadLibrary ? (
                <Link to="/rag/library" className="secondary-button page-link-button">
                  资料库
                </Link>
              ) : null}
            </div>

            {prefilledFromIntake && intakeContext ? (
              <div className="summary-note summary-note--soft case-context-note">
                <p>已从新建问诊带入当前病例，本页会沿用入口分层继续补充依据。</p>
                <div className="risk-strat-row">
                  <RiskLevelBadge riskLevel={intakeContext.riskLevel} />
                  <DispositionBadge dispositionLevel={intakeContext.dispositionLevel} />
                </div>
                {intakeContext.riskSummary ? <p>{intakeContext.riskSummary}</p> : null}
              </div>
            ) : null}

            <form className="intake-form-grid rag-form-grid" onSubmit={handleSubmit}>
              <label className="form-field form-field--full">
                <span>临床问题</span>
                <textarea
                  value={formState.clinicalQuestion}
                  onChange={(event) => updateField('clinicalQuestion', event.target.value)}
                  placeholder="例如：胸痛伴出汗时，基层首诊应优先关注哪些转诊信号？"
                  rows={4}
                />
              </label>

              <label className="form-field form-field--full">
                <span>患者背景</span>
                <textarea
                  value={formState.patientContext}
                  onChange={(event) => updateField('patientContext', event.target.value)}
                  placeholder="可补充主诉、现病史、生命体征或既往史。"
                  rows={5}
                />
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

              <div className="form-field form-field--actions">
                <span>操作</span>
                <button type="submit" className="primary-button" disabled={isSubmitting}>
                  {isSubmitting ? '处理中…' : '查看依据'}
                </button>
              </div>
            </form>
          </section>
        </div>

        <aside className="intake-sidepanel rag-sidepanel">
          <section className="page-card diagnosis-card case-evidence-panel">
            <div className="workspace-header workspace-header--tight">
              <div>
                <h2>当前病例依据页</h2>
                <p className="page-card__description">把分层、依据和辅助判断放在同一条临床链路中查看。</p>
              </div>
            </div>

            <div className="summary-list summary-list--inline">
              <div>
                <span>当前问题</span>
                <strong>{queryPreview || '待输入问题'}</strong>
              </div>
              <div>
                <span>依据状态</span>
                <strong>{evidenceStatusLabel}</strong>
              </div>
              <div>
                <span>辅助判断</span>
                <strong>{diagnosticStatusLabel}</strong>
              </div>
              <div>
                <span>命中主题</span>
                <strong>{matchedTopicsLabel}</strong>
              </div>
            </div>

            <div className="decision-section decision-section--strat">
              <div className="decision-section__header">
                <span className="decision-section__label">当前分层</span>
              </div>
              <div className="risk-strat-row">
                <RiskLevelBadge riskLevel={currentRiskLevel} />
                <DispositionBadge dispositionLevel={currentDispositionLevel} />
                <span className="risk-score-tag">{immediateReferralLabel}</span>
              </div>
              <div className="summary-note summary-note--soft">
                <p>{currentRiskSummary}</p>
                <p>{currentEvidenceAction}</p>
              </div>
            </div>

            <div className="decision-section">
              <div className="decision-section__header">
                <span className="decision-section__label">依据摘要</span>
              </div>
              {loadState === 'error' ? <p className="status-error">{error}</p> : null}

              {/* 流式输出显示区域 */}
              {isStreaming && streamedContent ? (
                <div className="summary-note summary-note--streaming">
                  <p className="streaming-indicator">⚡ 正在实时生成...</p>
                  <p>{streamedContent}</p>
                </div>
              ) : null}

              <div className="summary-note">
                <p>{result?.grounded_answer || (isStreaming ? '' : '检索后将在这里显示围绕当前病例整理的依据摘要。')}</p>
                <p>{result?.summary || intakeContext?.riskSummary || '当前尚未返回摘要。'}</p>
                <p>{result?.safety_note || diagnosticCard?.safety_note || '依据内容仅供辅助参考，请结合病史、查体与生命体征综合判断。'}</p>
                <p>{result?.disclaimer || diagnosticCard?.disclaimer || '仅供辅助参考，不替代医生判断、正式诊断、处方与转诊决策。'}</p>
              </div>
            </div>

            <div className="decision-section">
              <div className="decision-section__header">
                <span className="decision-section__label">临床判断支持</span>
              </div>

              <div className="summary-list summary-list--inline case-support-summary">
                <div>
                  <span>候选方向</span>
                  <strong>{candidateSummary}</strong>
                </div>
                <div>
                  <span>立即转诊</span>
                  <strong>{immediateReferralSummary}</strong>
                </div>
              </div>

              {diagnosticLoadState === 'error' ? <p className="status-error">{diagnosticError}</p> : null}

              {diagnosticLoadState === 'idle' ? (
                <div className="summary-note summary-note--soft">
                  <p>完成依据检索后，会在这里整理风险、候选方向、检查建议与初步处置。</p>
                </div>
              ) : null}

              {diagnosticLoadState === 'loading' ? (
                <div className="summary-note summary-note--soft">
                  <p>正在整理当前场景的辅助判断，请稍候。</p>
                </div>
              ) : null}

              {diagnosticCard ? (
                <>
                  <div className="diagnosis-section">
                    <h3>主诉摘要</h3>
                    <div className="summary-note">
                      <p>{diagnosticCard.chief_complaint_summary}</p>
                    </div>
                  </div>

                  <div className="diagnosis-section">
                    <h3>症状与体征</h3>
                    <div className="diagnosis-tags">
                      {diagnosticCard.symptoms_and_signs.map((item) => (
                        <span key={item} className="diagnosis-tag">{item}</span>
                      ))}
                    </div>
                  </div>

                  <div className="diagnosis-section">
                    <h3>候选方向</h3>
                    {diagnosticCard.suspected_conditions_top3.length ? (
                      <ul className="page-card__list diagnosis-candidate-list">
                        {diagnosticCard.suspected_conditions_top3.map((candidate) => (
                          <li key={candidate.name}>
                            <strong>{candidate.name}</strong>
                            <span>{candidate.reason}</span>
                            {candidate.source_refs?.length ? (
                              <SourceRefTags refs={candidate.source_refs} citations={diagnosticCard.references} />
                            ) : null}
                          </li>
                        ))}
                      </ul>
                    ) : (
                      <div className="summary-note summary-note--soft">
                        <p>当前依据不足，暂不展示候选方向。</p>
                      </div>
                    )}
                  </div>

                  <div className="diagnosis-section">
                    <h3>推荐检查项</h3>
                    <ul className="page-card__list diagnosis-list">
                      {diagnosticCard.recommended_checks.map((check, index) => (
                        <li key={check}>
                          {check}
                          {diagnosticCard.recommended_checks_refs?.[index]?.length ? (
                            <SourceRefTags refs={diagnosticCard.recommended_checks_refs[index]} citations={diagnosticCard.references} />
                          ) : null}
                        </li>
                      ))}
                    </ul>
                  </div>

                  <div className="diagnosis-section">
                    <h3>初步处置建议</h3>
                    <ul className="page-card__list diagnosis-list">
                      {diagnosticCard.initial_disposition.map((item, index) => (
                        <li key={item}>
                          {item}
                          {diagnosticCard.initial_disposition_refs?.[index]?.length ? (
                            <SourceRefTags refs={diagnosticCard.initial_disposition_refs[index]} citations={diagnosticCard.references} />
                          ) : null}
                        </li>
                      ))}
                    </ul>
                    <p className="diagnosis-referral-note">{diagnosticCard.immediate_referral.reason}</p>
                  </div>
                </>
              ) : null}
            </div>

            <div className="decision-section">
              <div className="decision-section__header">
                <span className="decision-section__label">参考来源</span>
              </div>

              {groupedEvidenceCitations.length ? (
                <div className="citation-list">
                  {groupedEvidenceCitations.map((group) => {
                    const groupLabel = `${group.sourceTitle} · ${group.contextLabel} · ${group.citations.length} 条片段`
                    return (
                      <details key={group.key} className="workspace-detail-group citation-group" open>
                        <summary>{groupLabel}</summary>
                        <div className="citation-group__content">
                          {group.citations.map((citation, index) => {
                            const sourceKindLabel =
                              citation.source_kind === 'seed'
                                ? '内置示例知识'
                                : citation.source_kind === 'uploaded_pdf'
                                  ? '上传 PDF 资料'
                                  : citation.source_kind || '资料来源'
                            const showPageNumber = citation.source_kind === 'uploaded_pdf' && citation.page_number > 0
                            const citationKey = `${group.key}-${index}`
                            const isExpanded = !!expandedCitations[citationKey]
                            const snippet = isExpanded
                              ? citation.snippet
                              : `${citation.snippet.slice(0, 110)}${citation.snippet.length > 110 ? '…' : ''}`
                            return (
                              <article key={citationKey} className="citation-card">
                                <strong>{citation.source_title || '未知来源'}</strong>
                                <span>
                                  {citation.section_title || '未分节'}
                                  {showPageNumber ? ` · 第 ${citation.page_number} 页` : ''}
                                </span>
                                <p>{snippet}</p>
                                <small>
                                  来源类型：{sourceKindLabel} · {citation.relevance_reason}
                                </small>
                                {citation.snippet.length > 110 ? (
                                  <div className="page-card__actions page-card__actions--inline">
                                    <button
                                      type="button"
                                      className="secondary-button"
                                      onClick={() =>
                                        setExpandedCitations((current) => ({
                                          ...current,
                                          [citationKey]: !current[citationKey],
                                        }))
                                      }
                                    >
                                      {isExpanded ? '收起片段' : '展开片段'}
                                    </button>
                                  </div>
                                ) : null}
                              </article>
                            )
                          })}
                        </div>
                      </details>
                    )
                  })}
                </div>
              ) : (
                <div className="summary-note summary-note--soft">
                  <p>当前暂无可展示的来源内容。</p>
                </div>
              )}
            </div>

            {canReadLibrary ? (
              <div className="page-card__actions page-card__actions--inline">
                <Link to="/rag/library" className="secondary-button page-link-button">
                  查看资料库
                </Link>
              </div>
            ) : null}
          </section>
        </aside>
      </section>
    </div>
  )
}

function buildCitationGroupKey(citation: RagCitation): string {
  const pagePart = citation.page_number > 0 ? `page-${citation.page_number}` : ''
  const sectionPart = citation.page_number > 0 ? '' : (citation.section_title || '').trim() || '未分节'
  return [(citation.source_title || '').trim(), pagePart, sectionPart].filter(Boolean).join('::')
}

function buildCitationGroupLabel(citation: RagCitation): string {
  if (citation.page_number > 0) {
    return `第 ${citation.page_number} 页`
  }

  return (citation.section_title || '').trim() || '未分节'
}

function groupCitationsBySource(citations: RagCitation[]): CitationGroup[] {
  const groups = new Map<string, CitationGroup>()

  citations.forEach((citation) => {
    const key = buildCitationGroupKey(citation)
    const existing = groups.get(key)
    if (existing) {
      existing.citations.push(citation)
      return
    }

    groups.set(key, {
      key,
      sourceTitle: citation.source_title || '未知来源',
      contextLabel: buildCitationGroupLabel(citation),
      citations: [citation],
    })
  })

  return Array.from(groups.values())
}

function truncate(str: string, maxLen: number): string {
  if (!str) return ''
  if (str.length <= maxLen) return str
  return str.slice(0, maxLen) + '…'
}

function deriveDispositionLevel(
  diagnosticCard: DiagnosticCardResponse | null,
  result: RagQueryResponse | null,
): string {
  if (diagnosticCard?.immediate_referral.recommended) {
    return 'immediate_referral'
  }

  if (diagnosticCard) {
    return 'close_observation'
  }

  if (result?.status === 'ok') {
    return 'routine'
  }

  return 'routine'
}

function RiskLevelBadge({ riskLevel }: { riskLevel: string }) {
  const normalized = (riskLevel || '').trim()
  const tone =
    normalized.includes('高风险')
      ? 'high'
      : normalized.includes('中高风险') || normalized.includes('中风险')
        ? 'medium'
        : normalized.includes('常规') || normalized.includes('低风险')
          ? 'low'
          : 'neutral'

  return <span className={`risk-pill risk-pill--${tone}`}>{normalized || '待评估'}</span>
}

function DispositionBadge({ dispositionLevel }: { dispositionLevel: string }) {
  const label =
    dispositionLevel === 'immediate_referral'
      ? '立即转诊'
      : dispositionLevel === 'urgent_review'
        ? '优先复核'
        : dispositionLevel === 'close_observation'
          ? '密切观察'
          : '常规处理'
  const tone =
    dispositionLevel === 'immediate_referral'
      ? 'alert'
      : dispositionLevel === 'urgent_review'
        ? 'warn'
        : dispositionLevel === 'close_observation'
          ? 'watch'
          : 'routine'

  return <span className={`disposition-badge disposition-badge--${tone}`}>{label}</span>
}

function SourceRefTags({ refs, citations }: { refs: number[]; citations: RagCitation[] }) {
  return (
    <span className="source-ref-tags">
      {refs.map((idx) => {
        const citation = citations[idx]
        if (!citation) return null
        return (
          <span
            key={idx}
            className="source-ref-tag"
            title={`${citation.source_title || '未知来源'} · ${citation.section_title || '未分节'}\n${citation.snippet.slice(0, 120)}`}
          >
            {truncate(citation.source_title || '未知来源', 10)}
          </span>
        )
      })}
    </span>
  )
}
