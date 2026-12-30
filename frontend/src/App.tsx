import { useState, useCallback, useEffect } from 'react'
import { RouterProvider } from 'react-router-dom'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { ReactQueryDevtools } from '@tanstack/react-query-devtools'
import { Toaster } from '@/components/ui/sonner'
import { AuthContext } from '@/stores/authStore'
import { router } from '@/router'
import { api } from '@/api'
import type { User } from '@/api/types'
import ClickSpark from '@/components/react-bits/ClickSpark/ClickSpark'
import Crosshair from '@/components/react-bits/Crosshair/Crosshair'
import TargetCursor from '@/components/react-bits/TargetCursor/TargetCursor'

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      staleTime: 1000 * 60 * 2, // 2 minutes
      retry: (failureCount, error) => {
        // Don't retry auth errors
        if (error && typeof error === 'object' && 'status' in error) {
          const status = (error as { status: number }).status
          if (status === 401 || status === 403 || status === 404) return false
        }
        return failureCount < 2
      },
    },
  },
})

export default function App() {
  const [user, setUserState] = useState<User | null>(null)
  const [isLoading, setLoading] = useState(true)

  const setUser = useCallback((u: User | null) => {
    setUserState(u)
  }, [])

  const logout = useCallback(async () => {
    try {
      await api.auth.logout()
    } catch {
      // ignore logout errors
    } finally {
      setUserState(null)
      queryClient.clear()
    }
  }, [])

  // Bootstrap: check if already authenticated
  useEffect(() => {
    api.auth.me()
      .then(res => setUserState(res.user))
      .catch(() => setUserState(null))
      .finally(() => setLoading(false))
  }, [])

  useEffect(() => {
    const syncStubData = (event: StorageEvent) => {
      if (event.key?.startsWith('provenance:stub:')) {
        queryClient.invalidateQueries()
      }
    }
    window.addEventListener('storage', syncStubData)
    return () => window.removeEventListener('storage', syncStubData)
  }, [])

  return (
    <QueryClientProvider client={queryClient}>
      <AuthContext.Provider
        value={{
          user,
          isAuthenticated: user !== null,
          isLoading,
          setUser,
          setLoading,
          logout,
        }}
      >
        <ClickSpark sparkColor="#00D1FF" sparkSize={8} sparkRadius={18} sparkCount={6}>
          <div className="relative min-h-screen bg-bg-primary">
            <Crosshair
              color="#00D1FF"
              opacity={0.55}
              thickness={1}
              gap={8}
              clickPulse
              hideCursor={false}
            />
            <TargetCursor
              spinDuration={2}
              hideDefaultCursor
              parallaxOn
              blendMode="normal"
              size={36}
              cornerSize={14}
              thickness={3}
              dotSize={6}
              targetSelector="a, button, [role='button'], input, select, textarea"
            />
            <RouterProvider router={router} />
            <Toaster
              position="bottom-right"
              toastOptions={{
                classNames: {
                  toast: 'bg-bg-elevated border border-border text-text-primary font-sans',
                  title: 'text-text-primary',
                  description: 'text-text-muted',
                },
              }}
            />
          </div>
        </ClickSpark>
      </AuthContext.Provider>
      <ReactQueryDevtools initialIsOpen={false} />
    </QueryClientProvider>
  )
}
