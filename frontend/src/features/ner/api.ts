/**
 * 医疗 NER API
 */
import { API_BASE_URL } from '../../shared/config/api'
import { postJson } from '../../shared/lib/http'

export type MedicalEntity = {
  text: string
  type: 'symptom' | 'disease' | 'medication' | 'examination' | 'vital_sign' | 'body_part'
  confidence: number
  context: string
}

export type NERResponse = {
  entities: MedicalEntity[]
  summary: string
  grouped: Record<string, MedicalEntity[]>
}

export type NERRequest = {
  text: string
}

/**
 * 提取医疗实体
 */
export async function extractMedicalEntities(text: string): Promise<NERResponse> {
  return postJson<NERResponse, NERRequest>(
    `${API_BASE_URL}/ner/extract`,
    { text }
  )
}
