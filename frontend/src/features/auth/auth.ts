import { createContext, useContext } from 'react'

import { API_BASE_URL } from '../../shared/config/api'

export const AUTH_SESSION_STORAGE_KEY = 'huizhen-ai.auth-session'

export type AuthUser = {
  id: string
  username: string
  email: string
  displayName: string
  department: string
  title: string
  isActive: boolean
  roleCodes: string[]
  permissionCodes: string[]
  loginAt: string
}

export type AuthSession = {
  accessToken: string
  refreshToken: string
  expiresAt: string
  user: AuthUser
}

export type AuthLoginPayload = {
  identifier: string
  password: string
}

export type AuthContextValue = {
  session: AuthSession | null
  user: AuthUser | null
  isAuthenticated: boolean
  isBootstrapping: boolean
  isSubmitting: boolean
  login: (payload: AuthLoginPayload) => Promise<void>
  logout: () => Promise<void>
  refreshSession: () => Promise<AuthSession | null>
  can: (permissionCode: string) => boolean
}

type ApiAuthUser = {
  id: string
  username: string
  email?: string
  display_name: string
  department: string
  title: string
  is_active: boolean
  role_codes: string[]
  permission_codes: string[]
  login_at?: string
}

type ApiAuthTokenResponse = {
  access_token: string
  refresh_token: string
  expires_in_seconds: number
  user: ApiAuthUser
}

type ApiAuthMeResponse = ApiAuthUser & {
  login_at: string
}

type PasswordResetRequestPayload = {
  identifier: string
}

export type PasswordResetRequestResult = {
  success: boolean
  message: string
  requestId: string
  channel: string
  maskedTarget: string
}

export type PasswordResetConfirmPayload = {
  requestId: string
  verificationCode: string
  newPassword: string
}

export type PasswordResetConfirmResult = {
  success: boolean
  message: string
}

type ApiErrorPayload = {
  detail?: unknown
  message?: unknown
}

type ApiPasswordResetRequestResponse = {
  success: boolean
  message: string
  request_id: string
  channel: string
  masked_target: string
}

type ApiPasswordResetConfirmResponse = {
  success: boolean
  message: string
}

export const AuthContext = createContext<AuthContextValue | null>(null)

export function useAuth(): AuthContextValue {
  const context = useContext(AuthContext)

  if (!context) {
    throw new Error('useAuth must be used within AuthProvider')
  }

  return context
}

export function readStoredAuthSession(): AuthSession | null {
  if (typeof window === 'undefined') {
    return null
  }

  const storedSession = window.localStorage.getItem(AUTH_SESSION_STORAGE_KEY)
  if (!storedSession) {
    return null
  }

  try {
    const parsedSession = JSON.parse(storedSession) as unknown
    if (isAuthSession(parsedSession)) {
      return parsedSession
    }
  } catch {
    // ignore malformed local session payloads and clear below
  }

  clearStoredAuthSession()
  return null
}

export function writeStoredAuthSession(session: AuthSession): void {
  if (typeof window === 'undefined') {
    return
  }

  window.localStorage.setItem(AUTH_SESSION_STORAGE_KEY, JSON.stringify(session))
}

export function clearStoredAuthSession(): void {
  if (typeof window === 'undefined') {
    return
  }

  window.localStorage.removeItem(AUTH_SESSION_STORAGE_KEY)
}

export async function loginApi(payload: AuthLoginPayload): Promise<AuthSession> {
  const response = await fetch(`${API_BASE_URL}/auth/login`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify({
      identifier: payload.identifier.trim(),
      password: payload.password,
    }),
  })

  return mapTokenResponse(await parseJsonResponse<ApiAuthTokenResponse>(response))
}

export async function requestPasswordResetApi(
  payload: PasswordResetRequestPayload,
): Promise<PasswordResetRequestResult> {
  const response = await fetch(`${API_BASE_URL}/auth/password/reset/request`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify({
      identifier: payload.identifier.trim(),
    }),
  })

  const result = await parseJsonResponse<ApiPasswordResetRequestResponse>(response)
  return {
    success: result.success,
    message: result.message,
    requestId: result.request_id,
    channel: result.channel,
    maskedTarget: result.masked_target,
  }
}

export async function confirmPasswordResetApi(
  payload: PasswordResetConfirmPayload,
): Promise<PasswordResetConfirmResult> {
  const response = await fetch(`${API_BASE_URL}/auth/password/reset/confirm`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify({
      request_id: payload.requestId,
      verification_code: payload.verificationCode.trim(),
      new_password: payload.newPassword,
    }),
  })

  const result = await parseJsonResponse<ApiPasswordResetConfirmResponse>(response)
  return {
    success: result.success,
    message: result.message,
  }
}

export async function refreshApi(refreshToken: string): Promise<AuthSession> {
  const response = await fetch(`${API_BASE_URL}/auth/refresh`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify({
      refresh_token: refreshToken,
    }),
  })

  return mapTokenResponse(await parseJsonResponse<ApiAuthTokenResponse>(response))
}

export async function logoutApi(refreshToken: string): Promise<void> {
  const response = await fetch(`${API_BASE_URL}/auth/logout`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify({
      refresh_token: refreshToken,
    }),
  })

  await parseJsonResponse(response)
}

export async function getMeApi(accessToken: string): Promise<AuthUser> {
  const response = await fetch(`${API_BASE_URL}/auth/me`, {
    headers: {
      Authorization: `Bearer ${accessToken}`,
    },
  })

  return mapAuthUser(await parseJsonResponse<ApiAuthMeResponse>(response))
}

export type ChangePasswordPayload = {
  currentPassword: string
  newPassword: string
}

export type ChangePasswordResult = {
  success: boolean
  message: string
}

export type MyEmailChangeRequestPayload = {
  newEmail: string
}

export type MyEmailChangeRequestResult = {
  success: boolean
  message: string
  requestId: string
  maskedTarget: string
}

export type MyEmailChangeConfirmPayload = {
  requestId: string
  verificationCode: string
}

export type MyEmailChangeConfirmResult = {
  success: boolean
  message: string
}

export async function changeMyPasswordApi(
  accessToken: string,
  payload: ChangePasswordPayload,
): Promise<ChangePasswordResult> {
  const response = await fetch(`${API_BASE_URL}/auth/me/password`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      Authorization: `Bearer ${accessToken}`,
    },
    body: JSON.stringify({
      current_password: payload.currentPassword,
      new_password: payload.newPassword,
    }),
  })

  const result = await parseJsonResponse<{ success: boolean; message: string }>(response)
  return { success: result.success, message: result.message }
}

export async function requestMyEmailChangeApi(
  accessToken: string,
  payload: MyEmailChangeRequestPayload,
): Promise<MyEmailChangeRequestResult> {
  const response = await fetch(`${API_BASE_URL}/auth/me/email/request`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      Authorization: `Bearer ${accessToken}`,
    },
    body: JSON.stringify({ new_email: payload.newEmail }),
  })
  const result = await parseJsonResponse<{ success: boolean; message: string; request_id: string; masked_target: string }>(response)
  return { success: result.success, message: result.message, requestId: result.request_id, maskedTarget: result.masked_target }
}

export async function confirmMyEmailChangeApi(
  accessToken: string,
  payload: MyEmailChangeConfirmPayload,
): Promise<MyEmailChangeConfirmResult> {
  const response = await fetch(`${API_BASE_URL}/auth/me/email/confirm`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      Authorization: `Bearer ${accessToken}`,
    },
    body: JSON.stringify({ request_id: payload.requestId, verification_code: payload.verificationCode }),
  })
  const result = await parseJsonResponse<{ success: boolean; message: string }>(response)
  return { success: result.success, message: result.message }
}

export function hasPermission(session: AuthSession | null, permissionCode: string): boolean {
  return session?.user.permissionCodes.includes(permissionCode) ?? false
}

function isAuthSession(value: unknown): value is AuthSession {
  if (!value || typeof value !== 'object') {
    return false
  }

  const session = value as Record<string, unknown>
  const user = session.user as Record<string, unknown> | undefined

  return (
    typeof session.accessToken === 'string' &&
    session.accessToken.trim() !== '' &&
    typeof session.refreshToken === 'string' &&
    session.refreshToken.trim() !== '' &&
    typeof session.expiresAt === 'string' &&
    !!user &&
    typeof user.id === 'string' &&
    typeof user.username === 'string' &&
    typeof user.displayName === 'string' &&
    typeof user.department === 'string' &&
    typeof user.title === 'string' &&
    typeof user.isActive === 'boolean' &&
    Array.isArray(user.roleCodes) &&
    Array.isArray(user.permissionCodes) &&
    typeof user.loginAt === 'string'
  )
}

function mapTokenResponse(response: ApiAuthTokenResponse): AuthSession {
  const expiresAt = new Date(Date.now() + response.expires_in_seconds * 1000).toISOString()
  return {
    accessToken: response.access_token,
    refreshToken: response.refresh_token,
    expiresAt,
    user: mapAuthUser({ ...response.user, login_at: response.user.login_at ?? '' }),
  }
}

function mapAuthUser(user: ApiAuthUser): AuthUser {
  return {
    id: user.id,
    username: user.username,
    email: user.email ?? '',
    displayName: user.display_name,
    department: user.department,
    title: user.title,
    isActive: user.is_active,
    roleCodes: user.role_codes,
    permissionCodes: user.permission_codes,
    loginAt: user.login_at ?? '',
  }
}

async function parseJsonResponse<T>(response: Response): Promise<T> {
  if (!response.ok) {
    let message = `Request failed with status ${response.status}`

    try {
      const payload = (await response.json()) as ApiErrorPayload
      message = getApiErrorMessage(payload, message)
    } catch {
      // ignore non-json error bodies
    }

    throw new Error(message)
  }

  if (response.status === 204) {
    return undefined as T
  }

  return response.json() as Promise<T>
}

function getApiErrorMessage(payload: ApiErrorPayload, fallbackMessage: string): string {
  const detailMessage = extractApiErrorMessage(payload.detail)
  if (detailMessage) {
    return detailMessage
  }

  const directMessage = extractApiErrorMessage(payload.message)
  if (directMessage) {
    return directMessage
  }

  return fallbackMessage
}

function extractApiErrorMessage(value: unknown): string {
  if (typeof value === 'string' && value.trim()) {
    return value.trim()
  }

  if (Array.isArray(value)) {
    const messages = value
      .map((item) => extractApiErrorMessage(item))
      .filter((message) => message.trim() !== '')

    return messages[0] ?? ''
  }

  if (value && typeof value === 'object') {
    const record = value as Record<string, unknown>

    if (typeof record.msg === 'string' && record.msg.trim()) {
      const location = Array.isArray(record.loc)
        ? record.loc
            .filter((part): part is string | number => typeof part === 'string' || typeof part === 'number')
            .join('.')
        : ''

      return location ? `${location}：${record.msg.trim()}` : record.msg.trim()
    }

    if (typeof record.detail === 'string' && record.detail.trim()) {
      return record.detail.trim()
    }

    if (typeof record.message === 'string' && record.message.trim()) {
      return record.message.trim()
    }
  }

  return ''
}
