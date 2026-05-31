import { API_BASE_URL } from '../../shared/config/api'
import { getJson } from '../../shared/lib/http'

export type SystemOverview = {
  patientCount: number
  consultationCount: number
  pendingReviewCount: number
  reviewedCount: number
  highRiskConsultationCount: number
  activeKnowledgeDocumentCount: number
}

export type DailyConsultationStat = {
  date: string
  count: number
}

export type RiskDistribution = {
  high: number
  medium: number
  low: number
}

export type ReviewThroughput = {
  pending: number
  reviewed: number
  needs_followup: number
}

export type TopChiefComplaint = {
  complaint: string
  count: number
}

export type RecentConsultationSummary = {
  id: string
  patient_name: string
  chief_complaint: string
  risk_level: string
  created_at: string
}

export type SystemAnalytics = {
  daily_consultations: DailyConsultationStat[]
  risk_distribution: RiskDistribution
  review_throughput: ReviewThroughput
  referral_rate: number
  top_chief_complaints: TopChiefComplaint[]
  recent_consultations: RecentConsultationSummary[]
}

type ApiSystemOverview = {
  patient_count: number
  consultation_count: number
  pending_review_count: number
  reviewed_count: number
  high_risk_consultation_count: number
  active_knowledge_document_count: number
}

type ApiDailyConsultationStat = {
  date: string
  count: number
}

type ApiRiskDistribution = {
  high: number
  medium: number
  low: number
}

type ApiReviewThroughput = {
  pending: number
  reviewed: number
  needs_followup: number
}

type ApiTopChiefComplaint = {
  complaint: string
  count: number
}

type ApiRecentConsultationSummary = {
  id: string
  patient_name: string
  chief_complaint: string
  risk_level: string
  created_at: string
}

type ApiSystemAnalytics = {
  daily_consultations: ApiDailyConsultationStat[]
  risk_distribution: ApiRiskDistribution
  review_throughput: ApiReviewThroughput
  referral_rate: number
  top_chief_complaints: ApiTopChiefComplaint[]
  recent_consultations: ApiRecentConsultationSummary[]
}

export async function getSystemOverview(): Promise<SystemOverview> {
  const response = await getJson<ApiSystemOverview>(`${API_BASE_URL}/system/overview`)
  return {
    patientCount: response.patient_count,
    consultationCount: response.consultation_count,
    pendingReviewCount: response.pending_review_count,
    reviewedCount: response.reviewed_count,
    highRiskConsultationCount: response.high_risk_consultation_count,
    activeKnowledgeDocumentCount: response.active_knowledge_document_count,
  }
}

export async function getSystemAnalytics(): Promise<SystemAnalytics> {
  const response = await getJson<ApiSystemAnalytics>(`${API_BASE_URL}/system/analytics`)
  return {
    daily_consultations: response.daily_consultations.map((d) => ({
      date: d.date,
      count: d.count,
    })),
    risk_distribution: {
      high: response.risk_distribution.high,
      medium: response.risk_distribution.medium,
      low: response.risk_distribution.low,
    },
    review_throughput: {
      pending: response.review_throughput.pending,
      reviewed: response.review_throughput.reviewed,
      needs_followup: response.review_throughput.needs_followup,
    },
    referral_rate: response.referral_rate,
    top_chief_complaints: response.top_chief_complaints.map((c) => ({
      complaint: c.complaint,
      count: c.count,
    })),
    recent_consultations: response.recent_consultations.map((c) => ({
      id: c.id,
      patient_name: c.patient_name,
      chief_complaint: c.chief_complaint,
      risk_level: c.risk_level,
      created_at: c.created_at,
    })),
  }
}
