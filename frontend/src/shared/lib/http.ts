type HttpAuthConfig = {
  getAccessToken: () => string | null
  refreshSession: () => Promise<unknown>
  clearSession: () => void
}

type ApiErrorPayload = {
  detail?: unknown
  message?: unknown
}

let authConfig: HttpAuthConfig | null = null

export function configureHttpAuth(config: HttpAuthConfig) {
  authConfig = config
}

async function parseJsonResponse<T>(response: Response): Promise<T> {
  if (!response.ok) {
    let message = `Request failed with status ${response.status}`

    if (response.status === 429) {
      message = '请求过于频繁，请稍后再试。'
    } else {
      try {
        const payload = (await response.json()) as ApiErrorPayload
        message = getApiErrorMessage(payload, message)
      } catch {
        // ignore non-json error bodies
      }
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

async function authorizedFetch(url: string, init?: RequestInit, retried = false): Promise<Response> {
  const headers = new Headers(init?.headers ?? {})
  const accessToken = authConfig?.getAccessToken() ?? null
  if (accessToken) {
    headers.set('Authorization', `Bearer ${accessToken}`)
  }

  const response = await fetch(url, {
    ...init,
    headers,
  })

  if (response.status !== 401 || retried || !authConfig) {
    return response
  }

  try {
    await authConfig.refreshSession()
  } catch {
    authConfig.clearSession()
    return response
  }

  const nextAccessToken = authConfig.getAccessToken()
  if (!nextAccessToken) {
    authConfig.clearSession()
    return response
  }

  const retryHeaders = new Headers(init?.headers ?? {})
  retryHeaders.set('Authorization', `Bearer ${nextAccessToken}`)
  return fetch(url, {
    ...init,
    headers: retryHeaders,
  })
}

export async function getJson<T>(url: string): Promise<T> {
  const response = await authorizedFetch(url)
  return parseJsonResponse<T>(response)
}

export async function postJson<TResponse, TRequest>(url: string, payload: TRequest): Promise<TResponse> {
  const response = await authorizedFetch(url, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify(payload),
  })

  return parseJsonResponse<TResponse>(response)
}

export async function postFormData<TResponse>(url: string, payload: FormData): Promise<TResponse> {
  const response = await authorizedFetch(url, {
    method: 'POST',
    body: payload,
  })

  return parseJsonResponse<TResponse>(response)
}

export async function patchJson<TResponse, TRequest>(url: string, payload: TRequest): Promise<TResponse> {
  const response = await authorizedFetch(url, {
    method: 'PATCH',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify(payload),
  })

  return parseJsonResponse<TResponse>(response)
}

export async function deleteJson(url: string): Promise<void> {
  const response = await authorizedFetch(url, {
    method: 'DELETE',
  })

  await parseJsonResponse<void>(response)
}

async function parseBlobResponse(response: Response): Promise<Response> {
  if (!response.ok) {
    let message = `Request failed with status ${response.status}`
    try {
      const payload = (await response.json()) as ApiErrorPayload
      message = getApiErrorMessage(payload, message)
    } catch {
      // ignore
    }
    throw new Error(message)
  }

  return response
}

export async function getForBlob(url: string): Promise<Response> {
  const response = await authorizedFetch(url)
  return parseBlobResponse(response)
}

export async function postForBlob(url: string): Promise<Response> {
  const response = await authorizedFetch(url, {
    method: 'POST',
  })

  return parseBlobResponse(response)
}
