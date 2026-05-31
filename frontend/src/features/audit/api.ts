import { API_BASE_URL } from '../../shared/config/api'
import { getJson } from '../../shared/lib/http'

export type AuditLogRecord = {
  id: string
  user_id: string
  user_name: string
  action: string
  target_type: string
  target_id: string
  detail: Record<string, unknown>
  ip_address: string
  created_at: string
}

export type AuditLogListResponse = {
  logs: AuditLogRecord[]
  total: number
  limit: number
  offset: number
}

export type AuditActionInfo = {
  code: string
  label: string
}

type ApiAuditLogRecord = {
  id: string
  user_id: string
  user_name: string
  action: string
  target_type: string
  target_id: string
  detail: Record<string, unknown>
  ip_address: string
  created_at: string
}

type ApiAuditLogListResponse = {
  logs: ApiAuditLogRecord[]
  total: number
  limit: number
  offset: number
}

type ApiAuditActionInfo = {
  code: string
  label: string
}

export async function listAuditLogs(params: {
  action?: string
  user_id?: string
  date_from?: string
  date_to?: string
  limit?: number
  offset?: number
}): Promise<AuditLogListResponse> {
  const query = new URLSearchParams()
  if (params.action) query.set('action', params.action)
  if (params.user_id) query.set('user_id', params.user_id)
  if (params.date_from) query.set('date_from', params.date_from)
  if (params.date_to) query.set('date_to', params.date_to)
  query.set('limit', String(params.limit ?? 20))
  query.set('offset', String(params.offset ?? 0))

  const response = await getJson<ApiAuditLogListResponse>(`${API_BASE_URL}/audit/logs?${query.toString()}`)
  return {
    logs: response.logs.map((log) => ({
      id: log.id,
      user_id: log.user_id,
      user_name: log.user_name,
      action: log.action,
      target_type: log.target_type,
      target_id: log.target_id,
      detail: log.detail ?? {},
      ip_address: log.ip_address,
      created_at: log.created_at,
    })),
    total: response.total,
    limit: response.limit,
    offset: response.offset,
  }
}

export async function listAuditActionTypes(): Promise<AuditActionInfo[]> {
  const response = await getJson<ApiAuditActionInfo[]>(`${API_BASE_URL}/audit/actions`)
  return response.map((item) => ({ code: item.code, label: item.label }))
}

export function formatAuditTime(isoString: string): string {
  try {
    const date = new Date(isoString)
    return date.toLocaleString('zh-CN', {
      year: 'numeric',
      month: '2-digit',
      day: '2-digit',
      hour: '2-digit',
      minute: '2-digit',
      second: '2-digit',
    })
  } catch {
    return isoString
  }
}

export function formatAuditDetail(detail: Record<string, unknown>): string {
  if (!detail || Object.keys(detail).length === 0) {
    return ''
  }

  const parts: string[] = []
  for (const [key, value] of Object.entries(detail)) {
    const label = {
      display_name: '姓名',
      username: '账号',
      patient_name: '患者',
      chief_complaint: '主诉',
      disposition: '复核结论',
      review_note: '复核备注',
      title: '资料标题',
      category: '分类',
      filename: '文件名',
    }[key] ?? key

    if (typeof value === 'string' && value.trim()) {
      parts.push(`${label}：${value}`)
    } else if (typeof value === 'boolean') {
      parts.push(`${label}：${value ? '是' : '否'}`)
    } else if (Array.isArray(value) && value.length > 0) {
      parts.push(`${label}：${value.join('、')}`)
    } else if (typeof value === 'object' && value !== null) {
      parts.push(`${label}：${JSON.stringify(value)}`)
    }
  }

  return parts.join('；')
}
