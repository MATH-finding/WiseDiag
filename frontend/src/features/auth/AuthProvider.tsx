import { useCallback, useEffect, useMemo, useState, type ReactNode } from 'react'

import { configureHttpAuth } from '../../shared/lib/http'
import {
  AuthContext,
  clearStoredAuthSession,
  getMeApi,
  hasPermission,
  loginApi,
  logoutApi,
  readStoredAuthSession,
  refreshApi,
  writeStoredAuthSession,
  type AuthContextValue,
  type AuthLoginPayload,
  type AuthSession,
} from './auth'

export function AuthProvider({ children }: { children: ReactNode }) {
  const [session, setSession] = useState<AuthSession | null>(() => readStoredAuthSession())
  const [isBootstrapping, setIsBootstrapping] = useState(true)
  const [isSubmitting, setIsSubmitting] = useState(false)

  const applySession = useCallback((nextSession: AuthSession | null) => {
    if (nextSession) {
      writeStoredAuthSession(nextSession)
      setSession(nextSession)
      return
    }

    clearStoredAuthSession()
    setSession(null)
  }, [])

  const refreshSession = useCallback(async (): Promise<AuthSession | null> => {
    const currentSession = readStoredAuthSession()
    if (!currentSession?.refreshToken) {
      applySession(null)
      return null
    }

    try {
      const refreshedSession = await refreshApi(currentSession.refreshToken)
      const user = await getMeApi(refreshedSession.accessToken)
      const nextSession = { ...refreshedSession, user }
      applySession(nextSession)
      return nextSession
    } catch {
      applySession(null)
      return null
    }
  }, [applySession])

  const login = useCallback(async (payload: AuthLoginPayload) => {
    setIsSubmitting(true)
    try {
      const nextSession = await loginApi(payload)
      const user = await getMeApi(nextSession.accessToken)
      applySession({ ...nextSession, user })
    } finally {
      setIsSubmitting(false)
    }
  }, [applySession])

  const logout = useCallback(async () => {
    const currentSession = readStoredAuthSession()
    setIsSubmitting(true)
    try {
      if (currentSession?.refreshToken) {
        try {
          await logoutApi(currentSession.refreshToken)
        } catch {
          // ignore logout failures and clear local session below
        }
      }
    } finally {
      applySession(null)
      setIsSubmitting(false)
    }
  }, [applySession])

  useEffect(() => {
    configureHttpAuth({
      getAccessToken: () => readStoredAuthSession()?.accessToken ?? null,
      refreshSession,
      clearSession: () => applySession(null),
    })
  }, [applySession, refreshSession])

  useEffect(() => {
    let cancelled = false

    async function bootstrap() {
      const storedSession = readStoredAuthSession()
      if (!storedSession) {
        if (!cancelled) {
          setIsBootstrapping(false)
        }
        return
      }

      try {
        const user = await getMeApi(storedSession.accessToken)
        if (!cancelled) {
          applySession({ ...storedSession, user })
        }
      } catch {
        if (!cancelled) {
          await refreshSession()
        }
      } finally {
        if (!cancelled) {
          setIsBootstrapping(false)
        }
      }
    }

    void bootstrap()

    return () => {
      cancelled = true
    }
  }, [applySession, refreshSession])

  const value = useMemo<AuthContextValue>(
    () => ({
      session,
      user: session?.user ?? null,
      isAuthenticated: session !== null,
      isBootstrapping,
      isSubmitting,
      login,
      logout,
      refreshSession,
      can: (permissionCode: string) => hasPermission(session, permissionCode),
    }),
    [isBootstrapping, isSubmitting, login, logout, refreshSession, session],
  )

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}
