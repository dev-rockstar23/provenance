import type { ReactNode } from 'react'
import { Navigate, Outlet, useLocation } from 'react-router-dom'
import { useAuth } from '@/stores/authStore'
import type { UserRole } from '@/api/types'
import PageLoader from './PageLoader'

interface Props {
  roles: UserRole[]
  children?: ReactNode
}

const ROLE_DASHBOARDS: Record<UserRole, string> = {
  admin:   '/admin/dashboard',
  officer: '/officer/dashboard',
  analyst: '/analyst/dashboard',
}

export default function ProtectedRoute({ roles, children }: Props) {
  const { user, isAuthenticated, isLoading } = useAuth()
  const location = useLocation()

  if (isLoading) return <PageLoader />

  if (!isAuthenticated) {
    return <Navigate to="/login" state={{ from: location }} replace />
  }

  if (user && !roles.includes(user.role)) {
    return <Navigate to={ROLE_DASHBOARDS[user.role]} replace />
  }

  return children ? <>{children}</> : <Outlet />
}
