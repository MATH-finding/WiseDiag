import { useEffect, useState } from 'react'

import { API_BASE_URL } from '../../shared/config/api'
import { postJson } from '../../shared/lib/http'
import {
  buildFallbackRiskAssessment,
  type RiskAssessmentInput,
  type RiskAssessmentResult,
  type RiskRuleTrace,
  type RiskVitalsSummary,
} from './riskAssessment'

export type RiskReviewPayload = RiskAssessmentInput
export type RiskReviewResult = RiskAssessmentResult
export type RiskReviewState = 'idle' | 'loading' | 'success' | 'error' | 'fallback'

export type RiskReviewViewModel = RiskReviewResult & {
  state: RiskReviewState
  statusText: string
  errorMessage: string
}

type ResolvedRiskReview =
  | {
      key: string
      state: 'success'
      result: RiskReviewResult
    }
  | {
      key: string
      state: 'fallback'
      result: RiskReviewResult
      errorMessage: string
    }

const defaultRiskResult: RiskReviewResult = {
  riskLevel: '待评估',
  detectedFlags: [],
  isSpecialPopulation: false,
  referralSuggestion: '请先补充主诉、现病史、生命体征与特殊人群信息，再由医生综合判断。',
  safetyNote: '当前信息仍有限，系统结果仅供辅助参考，不能替代医生面诊、诊断与转诊判断。',
  riskCode: 'unknown',
  riskScore: 0,
  riskSummary: '当前信息仍有限，建议继续补充病史、病程和生命体征后再判断。',
  dispositionLevel: 'routine',
  ruleTraces: [],
  vitalsSummary: {
    parsed: false,
    spo2: null,
    systolicBp: null,
    diastolicBp: null,
    heartRate: null,
    temperature: null,
    abnormalItems: [],
    triageHint: '',
    severeAbnormality: false,
    moderateAbnormality: false,
  },
  followupPriorities: [],
  specialPopulationLabel: '',
  engineVersion: 'risk-engine-v2',
  disclaimer: '仅供辅助参考，不替代医生判断、正式诊断、处方与转诊决策。',
}

export function useRiskReview(
  payload: RiskReviewPayload,
  options: { debounceMs?: number } = {},
): RiskReviewViewModel {
  const chiefComplaint = payload.chiefComplaint
  const presentIllness = payload.presentIllness
  const specialPopulation = payload.specialPopulation
  const vitalSigns = payload.vitalSigns
  const cacheKey = buildRiskReviewCacheKey({
    chiefComplaint,
    presentIllness,
    specialPopulation,
    vitalSigns,
  })
  const shouldRequest = shouldRequestRiskReview({
    chiefComplaint,
    presentIllness,
    specialPopulation,
    vitalSigns,
  })
  const cachedReview = getCachedRiskReview(cacheKey)
  const [resolvedReview, setResolvedReview] = useState<ResolvedRiskReview | null>(() => {
    return cachedReview
      ? {
          key: cacheKey,
          state: 'success',
          result: cachedReview,
        }
      : null
  })

  useEffect(() => {
    if (!shouldRequest || cachedReview) {
      return
    }

    let cancelled = false

    const timeoutId = window.setTimeout(() => {
      requestRiskReview({
        chiefComplaint,
        presentIllness,
        specialPopulation,
        vitalSigns,
      })
        .then((result) => {
          if (cancelled) {
            return
          }

          setCachedRiskReview(cacheKey, result)
          setResolvedReview({
            key: cacheKey,
            state: 'success',
            result,
          })
        })
        .catch((error: unknown) => {
          if (cancelled) {
            return
          }

          setResolvedReview({
            key: cacheKey,
            state: 'fallback',
            result: buildFallbackRiskAssessment({
              chiefComplaint,
              presentIllness,
              specialPopulation,
              vitalSigns,
            }),
            errorMessage: getErrorMessage(error),
          })
        })
    }, options.debounceMs ?? 320)

    return () => {
      cancelled = true
      window.clearTimeout(timeoutId)
    }
  }, [
    cacheKey,
    cachedReview,
    chiefComplaint,
    options.debounceMs,
    presentIllness,
    shouldRequest,
    specialPopulation,
    vitalSigns,
  ])

  if (!shouldRequest) {
    return createIdleRiskReviewViewModel()
  }

  if (cachedReview) {
    return createSuccessRiskReviewViewModel(cachedReview)
  }

  if (resolvedReview?.key === cacheKey) {
    if (resolvedReview.state === 'success') {
      return createSuccessRiskReviewViewModel(resolvedReview.result)
    }

    return createFallbackRiskReviewViewModel(resolvedReview.result, resolvedReview.errorMessage)
  }

  return createLoadingRiskReviewViewModel()
}

export function shouldRequestRiskReview({ chiefComplaint }: RiskReviewPayload): boolean {
  return chiefComplaint.trim() !== ''
}

export async function requestRiskReview(payload: RiskReviewPayload): Promise<RiskReviewResult> {
  const response = await postJson<ApiRiskReviewResponse, ApiRiskReviewRequest>(
    `${API_BASE_URL}/risk-review/evaluate`,
    {
      chief_complaint: payload.chiefComplaint,
      present_illness: payload.presentIllness,
      special_population: payload.specialPopulation,
      vital_signs: payload.vitalSigns ?? '',
      past_history: payload.pastHistory ?? '',
      allergy_history: payload.allergyHistory ?? '',
      medication_history: payload.medicationHistory ?? '',
    },
  )

  return mapApiRiskReview(response)
}

export function createIdleRiskReviewViewModel(): RiskReviewViewModel {
  return toRiskReviewViewModel(defaultRiskResult, {
    state: 'idle',
    statusText: '待输入后评估',
    errorMessage: '',
  })
}

export function createLoadingRiskReviewViewModel(previous?: RiskReviewViewModel): RiskReviewViewModel {
  return {
    ...(previous ?? createIdleRiskReviewViewModel()),
    state: 'loading',
    statusText: '风险评估中',
    errorMessage: '',
  }
}

export function createSuccessRiskReviewViewModel(result: RiskReviewResult): RiskReviewViewModel {
  return toRiskReviewViewModel(result, {
    state: 'success',
    statusText: '风险评估已完成',
    errorMessage: '',
  })
}

export function createFallbackRiskReviewViewModel(
  result: RiskReviewResult,
  errorMessage: string,
): RiskReviewViewModel {
  return toRiskReviewViewModel(result, {
    state: 'fallback',
    statusText: '风险评估服务暂不可用，已切换本地兜底',
    errorMessage,
  })
}

export function createErrorRiskReviewViewModel(errorMessage: string): RiskReviewViewModel {
  return toRiskReviewViewModel(defaultRiskResult, {
    state: 'error',
    statusText: '评估暂不可用',
    errorMessage,
  })
}

function toRiskReviewViewModel(
  result: RiskReviewResult,
  meta: Pick<RiskReviewViewModel, 'state' | 'statusText' | 'errorMessage'>,
): RiskReviewViewModel {
  return {
    ...result,
    ...meta,
  }
}

type ApiRiskReviewRequest = {
  chief_complaint: string
  present_illness: string
  special_population: string
  vital_signs: string
  past_history: string
  allergy_history: string
  medication_history: string
}

type ApiRiskRuleTrace = {
  label: string
  category: string
  matched_text: string
  effect: string
  weight: number
  reason: string
}

type ApiRiskVitalsSummary = {
  parsed: boolean
  spo2: number | null
  systolic_bp: number | null
  diastolic_bp: number | null
  heart_rate: number | null
  temperature: number | null
  abnormal_items: string[]
  triage_hint: string
  severe_abnormality: boolean
  moderate_abnormality: boolean
}

type ApiRiskReviewResponse = {
  risk_level: string
  detected_flags: string[]
  is_special_population: boolean
  referral_suggestion: string
  safety_note: string
  risk_code?: string
  risk_score?: number
  risk_summary?: string
  disposition_level?: string
  rule_traces?: ApiRiskRuleTrace[]
  vitals_summary?: ApiRiskVitalsSummary
  followup_priorities?: string[]
  special_population_label?: string
  engine_version?: string
  disclaimer: string
}

const riskReviewCache = new Map<string, RiskReviewResult>()

function buildRiskReviewCacheKey(payload: RiskReviewPayload): string {
  return JSON.stringify({
    chiefComplaint: payload.chiefComplaint.trim(),
    presentIllness: payload.presentIllness.trim(),
    specialPopulation: payload.specialPopulation.trim(),
    vitalSigns: (payload.vitalSigns ?? '').trim(),
    pastHistory: (payload.pastHistory ?? '').trim(),
    allergyHistory: (payload.allergyHistory ?? '').trim(),
    medicationHistory: (payload.medicationHistory ?? '').trim(),
  })
}

function getCachedRiskReview(cacheKey: string): RiskReviewResult | undefined {
  return riskReviewCache.get(cacheKey)
}

function setCachedRiskReview(cacheKey: string, result: RiskReviewResult): void {
  riskReviewCache.set(cacheKey, result)
}

function mapApiRiskReview(response: ApiRiskReviewResponse): RiskReviewResult {
  return {
    riskLevel: response.risk_level,
    detectedFlags: response.detected_flags,
    isSpecialPopulation: response.is_special_population,
    referralSuggestion: response.referral_suggestion,
    safetyNote: response.safety_note,
    riskCode: response.risk_code ?? 'unknown',
    riskScore: response.risk_score ?? 0,
    riskSummary: response.risk_summary ?? response.referral_suggestion,
    dispositionLevel: response.disposition_level ?? inferDispositionLevel(response.risk_level),
    ruleTraces: (response.rule_traces ?? []).map(mapApiRiskRuleTrace),
    vitalsSummary: mapApiRiskVitalsSummary(response.vitals_summary),
    followupPriorities: response.followup_priorities ?? [],
    specialPopulationLabel: response.special_population_label ?? '',
    engineVersion: response.engine_version ?? 'risk-engine-v2',
    disclaimer: response.disclaimer,
  }
}

function mapApiRiskRuleTrace(trace: ApiRiskRuleTrace): RiskRuleTrace {
  return {
    label: trace.label,
    category: trace.category,
    matchedText: trace.matched_text,
    effect: trace.effect,
    weight: trace.weight,
    reason: trace.reason,
  }
}

function mapApiRiskVitalsSummary(summary?: ApiRiskVitalsSummary): RiskVitalsSummary {
  if (!summary) {
    return defaultRiskResult.vitalsSummary
  }

  return {
    parsed: summary.parsed,
    spo2: summary.spo2,
    systolicBp: summary.systolic_bp,
    diastolicBp: summary.diastolic_bp,
    heartRate: summary.heart_rate,
    temperature: summary.temperature,
    abnormalItems: summary.abnormal_items,
    triageHint: summary.triage_hint,
    severeAbnormality: summary.severe_abnormality,
    moderateAbnormality: summary.moderate_abnormality,
  }
}

function inferDispositionLevel(riskLevel: string): string {
  if (riskLevel.includes('高风险')) {
    return 'immediate_referral'
  }
  if (riskLevel.includes('中高风险')) {
    return 'urgent_review'
  }
  if (riskLevel.includes('中风险') || riskLevel.includes('特殊人群')) {
    return 'close_observation'
  }
  return 'routine'
}

function getErrorMessage(error: unknown): string {
  if (error instanceof Error && error.message) {
    return error.message
  }

  return '无法连接风险评估服务'
}
