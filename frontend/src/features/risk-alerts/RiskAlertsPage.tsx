import { useMemo, useState } from 'react'

import { redFlagRules, type RiskRuleTrace } from '../intake/riskAssessment'
import { useRiskReview, type RiskReviewPayload, type RiskReviewViewModel } from '../intake/riskReview'

const initialScreeningState = {
  chiefComplaint: '',
  presentIllness: '',
  specialPopulation: '',
  vitalSigns: '',
}

type RuleCatalogCard = {
  title: string
  description: string
  items: string[]
}

export function RiskAlertsPage() {
  const [screeningState, setScreeningState] = useState(initialScreeningState)

  const riskPayload = useMemo<RiskReviewPayload>(
    () => ({
      chiefComplaint: screeningState.chiefComplaint,
      presentIllness: screeningState.presentIllness,
      specialPopulation: screeningState.specialPopulation,
      vitalSigns: screeningState.vitalSigns,
    }),
    [
      screeningState.chiefComplaint,
      screeningState.presentIllness,
      screeningState.specialPopulation,
      screeningState.vitalSigns,
    ],
  )

  const riskReview: RiskReviewViewModel = useRiskReview(riskPayload)
  const currentComplaint = screeningState.chiefComplaint.trim() || '待录入当前主诉'
  const currentScreeningAction = !screeningState.chiefComplaint.trim() && !screeningState.presentIllness.trim()
    ? '先补充当前症状信息'
    : riskReview.dispositionLevel === 'immediate_referral'
      ? '优先判断是否立即转诊'
      : riskReview.dispositionLevel === 'urgent_review'
        ? '优先由医生复核'
        : '继续常规评估并结合病史完善判断'
  const shouldShowPriorityAlert =
    riskReview.dispositionLevel === 'immediate_referral' || riskReview.dispositionLevel === 'urgent_review'
  const prioritizedFollowups = riskReview.followupPriorities.slice(0, 4)
  const groupedRuleCatalog = buildRuleCatalog(riskReview.ruleTraces)

  function updateField(field: keyof typeof initialScreeningState, value: string) {
    setScreeningState((current) => ({
      ...current,
      [field]: value,
    }))
  }

  return (
    <div className="page-stack page-stack--compact">
      <section className="hero-section">
        <div className="editorial-header">
          <span className="editorial-kicker">风险分层</span>
          <h2 className="dashboard-title">查看当前病例为何判为高 / 中 / 低风险</h2>
          <p className="hero-copy">录入当前症状后，系统会展示分层、处置级别、命中规则与生命体征解释。</p>
        </div>
      </section>

      {shouldShowPriorityAlert ? (
        <section className="intake-alert intake-alert--warning">
          <div>
            <span className="editorial-kicker">优先处理</span>
            <h3>{riskReview.dispositionLevel === 'immediate_referral' ? '请先完成转诊判断' : '请尽快由医生复核'}</h3>
            <p>{riskReview.referralSuggestion}</p>
          </div>
        </section>
      ) : null}

      <section className="section-block intake-layout editorial-split">
        <div className="intake-main">
          <section className="page-card">
            <div className="workspace-header">
              <div>
                <h2>当前筛查输入</h2>
                <p className="page-card__description">围绕当前病例补充主诉、现病史、生命体征与特殊人群信息。</p>
              </div>
            </div>

            <div className="summary-list summary-list--inline">
              <div>
                <span>当前对象</span>
                <strong>{currentComplaint}</strong>
              </div>
              <div>
                <span>当前动作</span>
                <strong>{currentScreeningAction}</strong>
              </div>
              <div>
                <span>评估状态</span>
                <strong>{riskReview.statusText}</strong>
              </div>
              <div>
                <span>特殊人群</span>
                <strong>{screeningState.specialPopulation || '无'}</strong>
              </div>
            </div>

            <div className="intake-form-grid risk-screening-grid">
              <label className="form-field form-field--full">
                <span>主诉</span>
                <textarea
                  value={screeningState.chiefComplaint}
                  onChange={(event) => updateField('chiefComplaint', event.target.value)}
                  placeholder="例如：胸痛 2 小时，伴大汗、胸闷"
                  rows={3}
                />
              </label>

              <label className="form-field form-field--full">
                <span>现病史</span>
                <textarea
                  value={screeningState.presentIllness}
                  onChange={(event) => updateField('presentIllness', event.target.value)}
                  placeholder="描述症状持续时间、是否加重、伴随症状与已采取处理"
                  rows={4}
                />
              </label>

              <label className="form-field form-field--full">
                <span>生命体征</span>
                <textarea
                  value={screeningState.vitalSigns}
                  onChange={(event) => updateField('vitalSigns', event.target.value)}
                  placeholder="例如：SpO2 91%，P 118 次/分，BP 92/58 mmHg"
                  rows={3}
                />
              </label>

              <label className="form-field">
                <span>特殊人群</span>
                <select
                  value={screeningState.specialPopulation}
                  onChange={(event) => updateField('specialPopulation', event.target.value)}
                >
                  <option value="">无</option>
                  <option value="儿童">儿童</option>
                  <option value="老人">老人</option>
                  <option value="孕妇">孕妇</option>
                </select>
              </label>
            </div>
          </section>
        </div>

        <aside className="intake-sidepanel">
          <section className="page-card decision-panel risk-explainer-panel">
            <div className="workspace-header workspace-header--tight">
              <div>
                <h2>风险引擎解释</h2>
                <p className="page-card__description">展示当前分层、命中规则和下一步处置依据。</p>
              </div>
            </div>

            <div className="decision-section decision-section--strat">
              <div className="decision-section__header">
                <span className="decision-section__label">当前分层</span>
              </div>
              <div className="risk-strat-row">
                <RiskLevelBadge riskCode={riskReview.riskCode} riskLevel={riskReview.riskLevel} />
                <DispositionBadge dispositionLevel={riskReview.dispositionLevel} />
                {riskReview.riskScore > 0 ? <span className="risk-score-tag">评分 {riskReview.riskScore}</span> : null}
              </div>
              {riskReview.isSpecialPopulation ? (
                <div className="special-pop-label">
                  <span>特殊人群：{riskReview.specialPopulationLabel || screeningState.specialPopulation}</span>
                </div>
              ) : null}
              <div className="summary-note summary-note--soft">
                <p>{riskReview.referralSuggestion}</p>
              </div>
            </div>

            {(riskReview.ruleTraces.length > 0 || riskReview.detectedFlags.length > 0) ? (
              <div className="decision-section">
                <div className="decision-section__header">
                  <span className="decision-section__label">触发依据</span>
                </div>
                {riskReview.ruleTraces.length > 0 ? (
                  <ul className="rule-trace-list">
                    {riskReview.ruleTraces.map((trace, index) => (
                      <li key={`${trace.label}-${index}`} className={`rule-trace-item rule-trace-item--${trace.effect}`}>
                        <div className="rule-trace-item__label">{trace.label}</div>
                        <div className="rule-trace-item__reason">{trace.reason}</div>
                      </li>
                    ))}
                  </ul>
                ) : (
                  <div className="summary-note summary-note--soft">
                    <p>当前命中风险线索：{riskReview.detectedFlags.join('、')}</p>
                  </div>
                )}
              </div>
            ) : null}

            {riskReview.vitalsSummary.parsed ? (
              <div className="decision-section">
                <div className="decision-section__header">
                  <span className="decision-section__label">生命体征解释</span>
                </div>
                <div className="vitals-compact-row">
                  {riskReview.vitalsSummary.spo2 !== null ? (
                    <div className={getVitalItemClassName(riskReview)}>
                      <span>SpO2</span>
                      <strong>{riskReview.vitalsSummary.spo2}%</strong>
                    </div>
                  ) : null}
                  {riskReview.vitalsSummary.systolicBp !== null ? (
                    <div className={getVitalItemClassName(riskReview)}>
                      <span>BP</span>
                      <strong>{riskReview.vitalsSummary.systolicBp}/{riskReview.vitalsSummary.diastolicBp}</strong>
                    </div>
                  ) : null}
                  {riskReview.vitalsSummary.heartRate !== null ? (
                    <div className={getVitalItemClassName(riskReview)}>
                      <span>HR</span>
                      <strong>{riskReview.vitalsSummary.heartRate}</strong>
                    </div>
                  ) : null}
                  {riskReview.vitalsSummary.temperature !== null ? (
                    <div className={getVitalItemClassName(riskReview)}>
                      <span>T</span>
                      <strong>{riskReview.vitalsSummary.temperature}℃</strong>
                    </div>
                  ) : null}
                </div>
                {riskReview.vitalsSummary.abnormalItems.length > 0 ? (
                  <div className="summary-note summary-note--soft">
                    <p>{riskReview.vitalsSummary.abnormalItems.join('；')}</p>
                  </div>
                ) : null}
                {riskReview.vitalsSummary.triageHint ? <p className="vitals-hint">{riskReview.vitalsSummary.triageHint}</p> : null}
              </div>
            ) : null}

            {prioritizedFollowups.length > 0 ? (
              <div className="decision-section">
                <div className="decision-section__header">
                  <span className="decision-section__label">建议立即确认</span>
                </div>
                <ul className="followup-priority-list">
                  {prioritizedFollowups.map((item, index) => (
                    <li key={`${item}-${index}`} className="followup-priority-item">{item}</li>
                  ))}
                </ul>
              </div>
            ) : null}

            <div className="decision-section">
              <div className="decision-section__header">
                <span className="decision-section__label">规则范围</span>
              </div>
              <div className="rule-catalog-grid">
                {groupedRuleCatalog.map((group) => (
                  <div key={group.title} className="rule-catalog-card">
                    <strong>{group.title}</strong>
                    <p>{group.description}</p>
                    <div className="risk-rule-tags">
                      {group.items.map((item) => (
                        <span key={item} className="risk-rule-tag">{item}</span>
                      ))}
                    </div>
                  </div>
                ))}
              </div>
            </div>

            <div className="summary-note">
              {riskReview.errorMessage ? <p>{riskReview.errorMessage}</p> : null}
              <p>{riskReview.safetyNote}</p>
              <p>{riskReview.disclaimer}</p>
            </div>
          </section>
        </aside>
      </section>
    </div>
  )
}

function buildRuleCatalog(ruleTraces: RiskRuleTrace[]): RuleCatalogCard[] {
  const matchedCategories = new Set(ruleTraces.map((trace) => trace.category))

  return [
    {
      title: '高危症状规则',
      description: matchedCategories.has('symptom') ? '当前已命中部分症状规则。' : '用于识别需要优先排查的危险主诉。',
      items: redFlagRules.map((rule) => rule.label),
    },
    {
      title: '生命体征规则',
      description: matchedCategories.has('vitals') ? '当前分层已参考生命体征异常。' : '血氧、血压、心率、体温异常会提高风险等级。',
      items: ['SpO2 异常', '低血压', '心率增快', '高热'],
    },
    {
      title: '特殊人群规则',
      description: matchedCategories.has('special_population') ? '当前已按特殊人群采用更保守阈值。' : '儿童、老人、孕妇等场景会采用更保守的分层策略。',
      items: ['儿童', '老人', '孕妇'],
    },
  ]
}

function getVitalItemClassName(riskReview: ReturnType<typeof useRiskReview>): string {
  if (riskReview.vitalsSummary.severeAbnormality) {
    return 'vitals-compact-item vitals-compact-item--alert'
  }

  if (riskReview.vitalsSummary.moderateAbnormality) {
    return 'vitals-compact-item vitals-compact-item--warn'
  }

  return 'vitals-compact-item'
}

function RiskLevelBadge({ riskCode, riskLevel }: { riskCode: string; riskLevel: string }) {
  const tone =
    riskCode === 'high'
      ? 'high'
      : riskCode === 'medium_high' || riskCode === 'medium'
        ? 'medium'
        : riskCode === 'low'
          ? 'low'
          : 'neutral'

  return <span className={`risk-pill risk-pill--${tone}`}>{riskLevel || '待评估'}</span>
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
