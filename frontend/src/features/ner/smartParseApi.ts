import { API_BASE_URL } from '../../shared/config/api'

export interface SmartParseRequest {
  chief_complaint: string
  present_illness: string
}

export interface SmartParseResponse {
  onset: string
  provocation: string
  quality: string
  region: string
  severity: string
  time: string
  confidence: number
  summary: string
}

export async function smartParseClinicalText(
  payload: SmartParseRequest
): Promise<SmartParseResponse> {
  // 获取认证 token
  const sessionStr = localStorage.getItem('huizhen-ai.auth-session')
  const token = sessionStr ? JSON.parse(sessionStr).accessToken : null

  const headers: Record<string, string> = {
    'Content-Type': 'application/json',
  }

  if (token) {
    headers['Authorization'] = `Bearer ${token}`
  }

  const response = await fetch(`${API_BASE_URL}/ner/smart-parse`, {
    method: 'POST',
    headers,
    body: JSON.stringify(payload),
  })

  if (!response.ok) {
    const errorText = await response.text()
    throw new Error(`智能解析失败: ${response.status} ${errorText}`)
  }

  return response.json()
}
