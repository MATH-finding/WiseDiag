import type { ReactNode } from 'react'

import { createBrowserRouter, Navigate } from 'react-router-dom'

import { AppLayout } from './AppLayout'
import { AuditLogPage } from '../features/audit/AuditLogPage'
import { DashboardPage } from './pages/DashboardPage'
import { SystemStatusPage } from './pages/SystemStatusPage'
import { PdfPreviewPage } from '../features/consultations/PdfPreviewPage'
import { ForgotPasswordPage } from '../features/auth/ForgotPasswordPage'
import { LoginPage } from '../features/auth/LoginPage'
import { RequireAuth } from '../features/auth/RequireAuth'
import { useAuth } from '../features/auth/auth'
import { IntakePage } from '../features/intake/IntakePage'
import { PatientsPage } from '../features/patients/PatientsPage'
import { RagLibraryPage } from '../features/rag/RagLibraryPage'
import { RagPdfPreviewPage } from '../features/rag/RagPdfPreviewPage'
import { RagPage } from '../features/rag/RagPage'
import { ReviewQueuePage } from '../features/review/ReviewQueuePage'
import { RiskAlertsPage } from '../features/risk-alerts/RiskAlertsPage'
import { UsersPage } from '../features/users/UsersPage'

export const router = createBrowserRouter([
  {
    path: '/login',
    element: <LoginPage />,
  },
  {
    path: '/forgot-password',
    element: <ForgotPasswordPage />,
  },
  {
    element: <RequireAuth />,
    children: [
      {
        path: '/',
        element: <AppLayout />,
        children: [
          {
            index: true,
            element: (
              <RequirePermission permission="consultations.read" fallbackTo="/users">
                <DashboardPage />
              </RequirePermission>
            ),
          },
          {
            path: 'intake',
            element: (
              <RequirePermission permission="consultations.read" fallbackTo="/users">
                <IntakePage />
              </RequirePermission>
            ),
          },
          {
            path: 'risk-alerts',
            element: (
              <RequirePermission permission="consultations.read" fallbackTo="/users">
                <RiskAlertsPage />
              </RequirePermission>
            ),
          },
          {
            path: 'patients',
            element: (
              <RequirePermission permission="patients.read" fallbackTo="/users">
                <PatientsPage />
              </RequirePermission>
            ),
          },
          {
            path: 'review-queue',
            element: (
              <RequirePermission permission="consultations.read" fallbackTo="/users">
                <ReviewQueuePage />
              </RequirePermission>
            ),
          },
          {
            path: 'consultations/:consultationId/pdf',
            element: (
              <RequirePermission permission="consultations.read" fallbackTo="/users">
                <PdfPreviewPage />
              </RequirePermission>
            ),
          },
          {
            path: 'rag',
            element: (
              <RequirePermission permission="rag.use" fallbackTo="/users">
                <RagPage />
              </RequirePermission>
            ),
          },
          {
            path: 'rag/library',
            element: (
              <RequirePermission permission="rag.library.read" fallbackTo="/rag">
                <RagLibraryPage />
              </RequirePermission>
            ),
          },
          {
            path: 'rag/library/:slug/pdf',
            element: (
              <RequirePermission permission="rag.library.read" fallbackTo="/rag">
                <RagPdfPreviewPage />
              </RequirePermission>
            ),
          },
          {
            path: 'users',
            element: (
              <RequirePermission permission="users.manage" fallbackTo="/system-status">
                <UsersPage />
              </RequirePermission>
            ),
          },
          {
            path: 'audit/logs',
            element: (
              <RequirePermission permission="users.manage" fallbackTo="/system-status">
                <AuditLogPage />
              </RequirePermission>
            ),
          },
          { path: 'system-status', element: <SystemStatusPage /> },
        ],
      },
    ],
  },
])

/* eslint-disable-next-line react-refresh/only-export-components */
function RequirePermission({
  permission,
  fallbackTo,
  children,
}: {
  permission: string
  fallbackTo: string
  children: ReactNode
}) {
  const { can } = useAuth()

  if (!can(permission)) {
    return <Navigate to={fallbackTo} replace />
  }

  return <>{children}</>
}
