/**
 * 智能追问 API
 */
import { API_BASE_URL } from '../../shared/config/api'
import { postJson } from '../../shared/lib/http'

export type FollowUpCheckRequest = {
  chief_complaint: string
  present_illness: string
  patient_context: string
  onset: string
  provocation: string
  quality: string
  region: string
  severity: string
  time: string
}

export type FollowUpCheckResponse = {
  need_followup: boolean
  completeness: number
  completeness_percentage: string
  next_question: string | null
  missing_fields: Array<{
    field: string
    label: string
    weight: number
  }>
  collected_fields: Array<{
    field: string
    label: string
    weight: number
  }>
}

/**
 * 检查是否需要追问
 */
export async function checkFollowUp(
  payload: FollowUpCheckRequest
): Promise<FollowUpCheckResponse> {
  return postJson<FollowUpCheckResponse, FollowUpCheckRequest>(
    `${API_BASE_URL}/intake/check-followup`,
    payload
  )
}

export type DeepFollowUpRequest = {
  chief_complaint: string
  present_illness: string
  onset: string
  provocation: string
  quality: string
  region: string
  severity: string
  time: string
  past_history: string
  medication_history: string
}

export type DeepFollowUpQuestion = {
  question: string
  reason: string
  category: string
}

export type DeepFollowUpResponse = {
  questions: DeepFollowUpQuestion[]
  summary: string
}

/**
 * 生成深度追问问题
 */
export async function generateDeepFollowUp(
  payload: DeepFollowUpRequest
): Promise<DeepFollowUpResponse> {
  return postJson<DeepFollowUpResponse, DeepFollowUpRequest>(
    `${API_BASE_URL}/intake/deep-followup`,
    payload
  )
}
