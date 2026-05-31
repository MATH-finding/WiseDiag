export const redFlagRules = [
  { label: '胸痛', keywords: ['胸痛'] },
  { label: '呼吸困难', keywords: ['呼吸困难', '气促'] },
  { label: '意识障碍', keywords: ['意识障碍'] },
  { label: '抽搐', keywords: ['抽搐'] },
  { label: '呕血', keywords: ['呕血'] },
  { label: '便血', keywords: ['便血'] },
  { label: '持续高热', keywords: ['持续高热', '高热'] },
] as const

const moderateRiskRules = [
  { label: '胸闷', keywords: ['胸闷'] },
  { label: '出汗', keywords: ['出汗', '大汗'] },
  { label: '发热', keywords: ['发热'] },
  { label: '咳嗽', keywords: ['咳嗽'] },
  { label: '黑便', keywords: ['黑便'] },
] as const

export type RiskAssessmentInput = {
  chiefComplaint: string
  presentIllness: string
  specialPopulation: string
  vitalSigns?: string
  pastHistory?: string
  allergyHistory?: string
  medicationHistory?: string
}

export type RiskRuleTrace = {
  label: string
  category: string
  matchedText: string
  effect: string
  weight: number
  reason: string
}

export type RiskVitalsSummary = {
  parsed: boolean
  spo2: number | null
  systolicBp: number | null
  diastolicBp: number | null
  heartRate: number | null
  temperature: number | null
  abnormalItems: string[]
  triageHint: string
  severeAbnormality: boolean
  moderateAbnormality: boolean
}

export type RiskAssessmentResult = {
  riskLevel: string
  detectedFlags: string[]
  isSpecialPopulation: boolean
  referralSuggestion: string
  safetyNote: string
  riskCode: string
  riskScore: number
  riskSummary: string
  dispositionLevel: string
  ruleTraces: RiskRuleTrace[]
  vitalsSummary: RiskVitalsSummary
  followupPriorities: string[]
  specialPopulationLabel: string
  engineVersion: string
  disclaimer: string
}

export function buildFallbackRiskAssessment({
  chiefComplaint,
  presentIllness,
  specialPopulation,
  vitalSigns = '',
}: RiskAssessmentInput): RiskAssessmentResult {
  const combinedText = `${chiefComplaint} ${presentIllness} ${vitalSigns}`.trim()
  const detectedFlags = redFlagRules.flatMap((rule) =>
    rule.keywords.some((keyword) => combinedText.includes(keyword)) ? [rule.label] : [],
  )
  const moderateFlags = moderateRiskRules.flatMap((rule) =>
    rule.keywords.some((keyword) => combinedText.includes(keyword)) ? [rule.label] : [],
  )
  const isSpecialPopulation = specialPopulation.trim() !== ''
  const vitalsSummary = parseFallbackVitalSigns(vitalSigns)
  const ruleTraces: RiskRuleTrace[] = []
  let riskScore = 0

  if (detectedFlags.length > 0) {
    riskScore += 4
    ruleTraces.push({
      label: `活动性高危线索：${detectedFlags.join('、')}`,
      category: 'symptom',
      matchedText: detectedFlags.join('、'),
      effect: 'raise',
      weight: 4,
      reason: '本地兜底规则命中高危症状关键词，应优先提高风险等级。',
    })
  }

  if (moderateFlags.length > 0) {
    riskScore += 2
    ruleTraces.push({
      label: `需重点复核：${moderateFlags.join('、')}`,
      category: 'symptom',
      matchedText: moderateFlags.join('、'),
      effect: 'raise',
      weight: 2,
      reason: '本地兜底规则命中需要重点复核的症状线索。',
    })
  }

  if (isSpecialPopulation) {
    riskScore += 1
    ruleTraces.push({
      label: `特殊人群：${specialPopulation}`,
      category: 'special_population',
      matchedText: specialPopulation,
      effect: 'raise',
      weight: 1,
      reason: '特殊人群场景下建议使用更保守的评估阈值。',
    })
  }

  if (vitalsSummary.severeAbnormality) {
    riskScore += 4
    ruleTraces.push({
      label: '生命体征明显异常',
      category: 'vitals',
      matchedText: vitalsSummary.abnormalItems.join('；'),
      effect: 'raise',
      weight: 4,
      reason: '生命体征提示存在明显危险信号。',
    })
  } else if (vitalsSummary.moderateAbnormality) {
    riskScore += 2
    ruleTraces.push({
      label: '生命体征需重点复核',
      category: 'vitals',
      matchedText: vitalsSummary.abnormalItems.join('；'),
      effect: 'raise',
      weight: 2,
      reason: '生命体征存在需要尽快复测与复核的异常。',
    })
  }

  const { riskCode, riskLevel, dispositionLevel } = resolveFallbackRiskLevel({
    detectedFlags,
    moderateFlags,
    isSpecialPopulation,
    vitalsSummary,
    riskScore,
  })

  const followupPriorities = buildFallbackFollowupPriorities({
    detectedFlags,
    moderateFlags,
    isSpecialPopulation,
    specialPopulation,
    vitalsSummary,
  })

  const riskSummary = buildFallbackRiskSummary({
    riskCode,
    detectedFlags,
    moderateFlags,
    specialPopulation,
    vitalsSummary,
  })

  return {
    riskLevel,
    detectedFlags: [...detectedFlags, ...moderateFlags],
    isSpecialPopulation,
    referralSuggestion:
      dispositionLevel === 'immediate_referral'
        ? '当前存在高危活动性线索，建议优先进入风险预警 / 转诊链路，并尽快由医生进一步评估。'
        : dispositionLevel === 'urgent_review'
          ? '当前存在需要尽快复核的风险线索，建议优先补充生命体征、关键病程并由医生决定是否升级评估。'
          : isSpecialPopulation
            ? '属于特殊人群，建议使用更保守的问诊与转诊策略，并尽早由医生复核。'
            : '当前未命中明确高危线索，可继续完成结构化问诊并交由医生综合判断。',
    safetyNote:
      dispositionLevel === 'immediate_referral'
        ? '当前结果来自本地兜底规则；若高危症状仍在持续或伴生命体征异常，应优先急诊评估或转诊。'
        : '当前结果来自本地兜底规则，仅供辅助参考；如后端评估不可用，请优先结合生命体征与医生判断。',
    riskCode,
    riskScore,
    riskSummary,
    dispositionLevel,
    ruleTraces,
    vitalsSummary,
    followupPriorities,
    specialPopulationLabel: specialPopulation.trim(),
    engineVersion: 'fallback-risk-engine-v1',
    disclaimer: '仅供辅助参考，不替代医生判断、正式诊断、处方与转诊决策。',
  }
}

export const assessRisk = buildFallbackRiskAssessment

function resolveFallbackRiskLevel({
  detectedFlags,
  moderateFlags,
  isSpecialPopulation,
  vitalsSummary,
  riskScore,
}: {
  detectedFlags: string[]
  moderateFlags: string[]
  isSpecialPopulation: boolean
  vitalsSummary: RiskVitalsSummary
  riskScore: number
}): { riskCode: string; riskLevel: string; dispositionLevel: string } {
  if (detectedFlags.length > 0 || vitalsSummary.severeAbnormality) {
    return {
      riskCode: 'high',
      riskLevel: '高风险优先评估',
      dispositionLevel: 'immediate_referral',
    }
  }

  if ((isSpecialPopulation && vitalsSummary.moderateAbnormality) || riskScore >= 5) {
    return {
      riskCode: 'medium_high',
      riskLevel: '中高风险谨慎评估',
      dispositionLevel: 'urgent_review',
    }
  }

  if (moderateFlags.length > 0 || vitalsSummary.moderateAbnormality || isSpecialPopulation) {
    return {
      riskCode: 'medium',
      riskLevel: '中风险建议医生复核',
      dispositionLevel: 'close_observation',
    }
  }

  return {
    riskCode: chiefComplaintLooksEmpty(detectedFlags, moderateFlags) ? 'unknown' : 'low',
    riskLevel: chiefComplaintLooksEmpty(detectedFlags, moderateFlags) ? '信息不足待补充' : '常规问诊继续',
    dispositionLevel: 'routine',
  }
}

function buildFallbackRiskSummary({
  riskCode,
  detectedFlags,
  moderateFlags,
  specialPopulation,
  vitalsSummary,
}: {
  riskCode: string
  detectedFlags: string[]
  moderateFlags: string[]
  specialPopulation: string
  vitalsSummary: RiskVitalsSummary
}): string {
  const parts: string[] = []
  if (detectedFlags.length > 0) {
    parts.push(`当前存在活动性高危线索：${detectedFlags.join('、')}`)
  } else if (moderateFlags.length > 0) {
    parts.push(`当前需重点复核的线索包括：${moderateFlags.join('、')}`)
  }

  if (vitalsSummary.abnormalItems.length > 0) {
    parts.push(`生命体征提示：${vitalsSummary.abnormalItems.join('；')}`)
  }

  if (specialPopulation.trim()) {
    parts.push(`患者属于${specialPopulation.trim()}，评估阈值应更保守`)
  }

  if (!parts.length) {
    return '当前信息仍有限，建议继续补充病史、病程和生命体征后再判断。'
  }

  const prefix =
    riskCode === 'high'
      ? '建议优先转诊或急诊评估。'
      : riskCode === 'medium_high'
        ? '建议尽快由医生复核并评估是否升级处理。'
        : riskCode === 'medium'
          ? '建议补充生命体征并完成医生复核。'
          : '目前可继续常规问诊，但仍需结合病程变化观察。'

  return `${prefix} ${parts.join('；')}。`
}

function buildFallbackFollowupPriorities({
  detectedFlags,
  moderateFlags,
  isSpecialPopulation,
  specialPopulation,
  vitalsSummary,
}: {
  detectedFlags: string[]
  moderateFlags: string[]
  isSpecialPopulation: boolean
  specialPopulation: string
  vitalsSummary: RiskVitalsSummary
}): string[] {
  const items: string[] = []
  if (detectedFlags.length > 0) {
    items.push(`请立即确认 ${detectedFlags.join('、')} 是否仍在持续或进行性加重。`)
  }
  if (vitalsSummary.parsed) {
    items.push('请确认生命体征是否为本次发作时实时测得，并尽快完成复测。')
  } else {
    items.push('请尽快补充血压、心率、体温、血氧等生命体征。')
  }
  if (moderateFlags.length > 0) {
    items.push(`请继续追问 ${moderateFlags.join('、')} 的起病时间、伴随症状和缓解情况。`)
  }
  if (isSpecialPopulation) {
    items.push(`请结合${specialPopulation.trim()}场景补充更保守的危险信号筛查。`)
  }
  return Array.from(new Set(items)).slice(0, 4)
}

function parseFallbackVitalSigns(text: string): RiskVitalsSummary {
  const normalized = text.replace('％', '%')
  const spo2Match = normalized.match(/(?:spo2|spo₂|血氧(?:饱和度)?)[^\d]{0,4}(\d{2,3}(?:\.\d+)?)\s*%?/i)
  const bpMatch = normalized.match(/(?:bp|血压)[^\d]{0,4}(\d{2,3})\s*\/\s*(\d{2,3})/i)
  const hrMatch = normalized.match(/(?:心率|脉搏|hr|(?:^|[\s，,;；])P)[^\d]{0,4}(\d{2,3})/i)
  const tempMatch = normalized.match(/(?:体温|(?:^|[\s，,;；])T)[^\d]{0,4}(\d{2}(?:\.\d+)?)/i)

  const spo2 = spo2Match ? Number(spo2Match[1]) : null
  const systolicBp = bpMatch ? Number(bpMatch[1]) : null
  const diastolicBp = bpMatch ? Number(bpMatch[2]) : null
  const heartRate = hrMatch ? Number(hrMatch[1]) : null
  const temperature = tempMatch ? Number(tempMatch[1]) : null

  const abnormalItems: string[] = []
  let severeAbnormality = false
  let moderateAbnormality = false

  if (spo2 !== null) {
    if (spo2 < 93) {
      severeAbnormality = true
      abnormalItems.push(`SpO2 ${formatVitalNumber(spo2)}% 偏低`)
    } else if (spo2 < 95) {
      moderateAbnormality = true
      abnormalItems.push(`SpO2 ${formatVitalNumber(spo2)}% 需警惕低氧`)
    }
  }

  if (systolicBp !== null && diastolicBp !== null) {
    if (systolicBp < 90) {
      severeAbnormality = true
      abnormalItems.push(`血压 ${systolicBp}/${diastolicBp} mmHg 偏低`)
    } else if (systolicBp < 100 || diastolicBp < 60) {
      moderateAbnormality = true
      abnormalItems.push(`血压 ${systolicBp}/${diastolicBp} mmHg 需复核`)
    }
  }

  if (heartRate !== null) {
    if (heartRate >= 130) {
      severeAbnormality = true
      abnormalItems.push(`心率 ${heartRate} 次/分偏快`)
    } else if (heartRate >= 110) {
      moderateAbnormality = true
      abnormalItems.push(`心率 ${heartRate} 次/分需警惕`)
    }
  }

  if (temperature !== null) {
    if (temperature >= 40) {
      severeAbnormality = true
      abnormalItems.push(`体温 ${formatVitalNumber(temperature)}℃ 很高`)
    } else if (temperature >= 38.5) {
      moderateAbnormality = true
      abnormalItems.push(`体温 ${formatVitalNumber(temperature)}℃ 偏高`)
    }
  }

  return {
    parsed: [spo2, systolicBp, diastolicBp, heartRate, temperature].some((value) => value !== null),
    spo2,
    systolicBp,
    diastolicBp,
    heartRate,
    temperature,
    abnormalItems,
    triageHint: severeAbnormality
      ? '生命体征存在明显异常，建议优先完成急危重症筛查与转诊判断。'
      : moderateAbnormality
        ? '生命体征存在需要重点复核的异常，建议尽快复测并结合病程决定是否升级评估。'
        : '',
    severeAbnormality,
    moderateAbnormality,
  }
}

function chiefComplaintLooksEmpty(detectedFlags: string[], moderateFlags: string[]): boolean {
  return detectedFlags.length === 0 && moderateFlags.length === 0
}

function formatVitalNumber(value: number): string {
  return Number.isInteger(value) ? String(value) : value.toFixed(1)
}
