import { createContext, useContext } from 'react'
import type { User, UserRole } from '@/api/types'

export interface AuthState {
  user: User | null
  isAuthenticated: boolean
  isLoading: boolean
}

export interface AuthContextValue extends AuthState {
  setUser: (user: User | null) => void
  setLoading: (loading: boolean) => void
  logout: () => void
}

export const AuthContext = createContext<AuthContextValue | null>(null)

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext)
  if (!ctx) throw new Error('useAuth must be used inside <AuthProvider>')
  return ctx
}

export function useCurrentUser(): User {
  const { user } = useAuth()
  if (!user) throw new Error('No authenticated user')
  return user
}

export function useRole(): UserRole | null {
  const { user } = useAuth()
  return user?.role ?? null
}

export function useIsRole(...roles: UserRole[]): boolean {
  const { user } = useAuth()
  return user ? roles.includes(user.role) : false
}
