import { createBrowserRouter, Navigate } from 'react-router-dom'
import { lazy, Suspense, type ReactElement } from 'react'
import ProtectedRoute from '@/components/shared/ProtectedRoute'
import AdminLayout from '@/components/layout/AdminLayout'
import OfficerLayout from '@/components/layout/OfficerLayout'
import AnalystLayout from '@/components/layout/AnalystLayout'
import SharedLayout from '@/components/layout/SharedLayout'
import PageLoader from '@/components/shared/PageLoader'

// Lazy-loaded pages
const Login            = lazy(() => import('@/pages/Login'))
const AdminLogin       = lazy(() => import('@/pages/AdminLogin'))
const AdminOTPVerify   = lazy(() => import('@/pages/AdminOTPVerify'))
const AdminDashboard   = lazy(() => import('@/pages/AdminDashboard'))
const UserManagement   = lazy(() => import('@/pages/UserManagement'))
const KeyManagement    = lazy(() => import('@/pages/KeyManagement'))
const AuditTrail       = lazy(() => import('@/pages/AuditTrail'))
const SecurityMonitor  = lazy(() => import('@/pages/SecurityMonitoring'))
const SystemHealth     = lazy(() => import('@/pages/SystemHealth'))
const OfficerDashboard = lazy(() => import('@/pages/OfficerDashboard'))
const EvidenceFolders   = lazy(() => import('@/pages/EvidenceFolders'))
const Cases            = lazy(() => import('@/pages/Cases'))
const RegisterEvidence = lazy(() => import('@/pages/RegisterEvidence'))
const AnalystDashboard = lazy(() => import('@/pages/AnalystDashboard'))
const Reports          = lazy(() => import('@/pages/Reports'))
const EvidenceRegistry = lazy(() => import('@/pages/EvidenceRegistry'))
const EvidenceDetail   = lazy(() => import('@/pages/EvidenceDetail'))
const EvidenceVerify   = lazy(() => import('@/pages/EvidenceVerification'))
const ChainOfCustody   = lazy(() => import('@/pages/ChainOfCustody'))
const UserProfile      = lazy(() => import('@/pages/UserProfile'))

const wrap = (el: ReactElement) => (
  <Suspense fallback={<PageLoader />}>{el}</Suspense>
)

export const router = createBrowserRouter([
  // ── Public ────────────────────────────────────────────────────────────────
  { path: '/login',            element: wrap(<Login />) },
  { path: '/admin',            element: wrap(<AdminLogin />) },   // secret admin entry
  { path: '/admin/otp-verify', element: wrap(<AdminOTPVerify />) },

  // ── Admin panel ───────────────────────────────────────────────────────────
  {
    element: (
      <ProtectedRoute roles={['admin']}>
        <AdminLayout />
      </ProtectedRoute>
    ),
    children: [
      { path: '/admin/dashboard', element: wrap(<AdminDashboard />) },
      { path: '/admin/users',     element: wrap(<UserManagement />) },
      { path: '/admin/keys',      element: wrap(<KeyManagement />) },
      { path: '/admin/audit',     element: wrap(<AuditTrail />) },
      { path: '/admin/security',  element: wrap(<SecurityMonitor />) },
      { path: '/admin/health',    element: wrap(<SystemHealth />) },
    ],
  },

  // ── Officer panel ─────────────────────────────────────────────────────────
  {
    element: (
      <ProtectedRoute roles={['officer']}>
        <OfficerLayout />
      </ProtectedRoute>
    ),
    children: [
      { path: '/officer/dashboard',  element: wrap(<OfficerDashboard />) },
      { path: '/officer/evidence-folders', element: wrap(<EvidenceFolders />) },
      { path: '/cases',              element: wrap(<Cases />) },
      { path: '/evidence/register',  element: wrap(<RegisterEvidence />) },
    ],
  },

  // ── Analyst panel ─────────────────────────────────────────────────────────
  {
    element: (
      <ProtectedRoute roles={['analyst']}>
        <AnalystLayout />
      </ProtectedRoute>
    ),
    children: [
      { path: '/analyst/dashboard', element: wrap(<AnalystDashboard />) },
      { path: '/reports',           element: wrap(<Reports />) },
    ],
  },

  // ── Shared pages (all authenticated roles) ────────────────────────────────
  {
    element: (
      <ProtectedRoute roles={['officer', 'analyst', 'admin']}>
        <SharedLayout />
      </ProtectedRoute>
    ),
    children: [
      { path: '/evidence',               element: wrap(<EvidenceRegistry />) },
      { path: '/evidence/:id',           element: wrap(<EvidenceDetail />) },
      { path: '/evidence/:id/verify',    element: wrap(<EvidenceVerify />) },
      { path: '/evidence/:id/custody',   element: wrap(<ChainOfCustody />) },
      { path: '/profile',                element: wrap(<UserProfile />) },
    ],
  },

  // ── Root redirect ─────────────────────────────────────────────────────────
  { path: '/', element: <Navigate to="/login" replace /> },
  { path: '*', element: <Navigate to="/login" replace /> },
])
