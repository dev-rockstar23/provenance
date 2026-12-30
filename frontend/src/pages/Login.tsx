import { useState } from 'react'
import { useNavigate, useLocation } from 'react-router-dom'
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { z } from 'zod'
import { Eye, EyeOff, Shield, Lock } from 'lucide-react'
import { motion } from 'motion/react'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs'
import { useAuth } from '@/stores/authStore'
import { api } from '@/api'
import LetterGlitch from '@/components/react-bits/LetterGlitch/LetterGlitch'
import { cn } from '@/lib/utils'
import type { UserRole } from '@/api/types'

const schema = z.object({
  username: z.string().min(1, 'Username is required'),
  password: z.string().min(1, 'Password is required'),
})
type FormData = z.infer<typeof schema>

const ROLE_DASHBOARDS: Record<UserRole, string> = {
  admin:   '/admin/dashboard',
  officer: '/officer/dashboard',
  analyst: '/analyst/dashboard',
}

export default function Login() {
  const navigate = useNavigate()
  const location = useLocation()
  const { setUser } = useAuth()
  const [showPass, setShowPass] = useState(false)
  const [error, setError]       = useState<string | null>(null)
  const [loading, setLoading]   = useState(false)

  const form = useForm<FormData>({ resolver: zodResolver(schema) })

  async function handleLogin(data: FormData, role: 'officer' | 'analyst') {
    setError(null)
    setLoading(true)
    try {
      const res = await api.auth.login({ username: data.username, password: data.password })
      setUser(res.user)
      const from = (location.state as { from?: { pathname: string } })?.from?.pathname
      navigate(from ?? ROLE_DASHBOARDS[res.user.role], { replace: true })
    } catch (err: unknown) {
      const msg = err && typeof err === 'object' && 'message' in err
        ? (err as { message: string }).message
        : 'Invalid credentials'
      setError(msg)
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="fixed inset-0 flex items-center justify-center overflow-hidden bg-bg-primary">
      {/* Background */}
      <LetterGlitch
        className="absolute inset-0 z-0"
        glitchColors={['#00D1FF', '#2979FF', '#8B5CF6']}
        baseColor="#0B1020"
        baseOpacity={0.6}
        glitchAmount={0.08}
        speed={0.6}
        density={0.7}
        intro
      />

      {/* Centered card */}
      <motion.div
        initial={{ opacity: 0, scale: 0.96, y: 16 }}
        animate={{ opacity: 1, scale: 1, y: 0 }}
        transition={{ duration: 0.4, ease: [0.4, 0, 0.2, 1] }}
        className="relative z-10 w-full max-w-sm mx-auto px-4"
      >
        <div className="glass-card p-8 space-y-6">
          {/* Header */}
          <div className="text-center space-y-2">
            <div className="flex items-center justify-center mb-4">
              <div className="w-10 h-10 rounded-lg flex items-center justify-center"
                style={{ background: 'rgba(0,209,255,0.1)', border: '1px solid rgba(0,209,255,0.3)' }}>
                <Shield className="w-5 h-5 text-accent-cyan" />
              </div>
            </div>
            <h1 className="font-mono text-2xl font-semibold text-accent-cyan tracking-widest">
              PROVENANCE
            </h1>
            <p className="text-text-muted text-xs font-mono tracking-wide">
              Digital Evidence Provenance &amp; Custody Management System
            </p>
            <p className="font-mono text-[10px] tracking-[0.25em] uppercase"
              style={{ color: 'rgba(198,206,219,0.4)' }}>
              Every Evidence · Every Transfer · Every Trace
            </p>
          </div>

          {/* Error */}
          {error && (
            <motion.div
              initial={{ opacity: 0, y: -4 }}
              animate={{ opacity: 1, y: 0 }}
              className="flex items-center gap-2 px-3 py-2 rounded"
              style={{ background: 'rgba(239,68,68,0.1)', border: '1px solid rgba(239,68,68,0.3)' }}
            >
              <Lock className="w-3 h-3 text-critical flex-shrink-0" />
              <p className="text-critical text-xs font-mono">{error}</p>
            </motion.div>
          )}

          {/* Role tabs — Officer and Analyst only */}
          <Tabs defaultValue="officer" onValueChange={() => { setError(null); form.reset() }}>
            <TabsList className="grid grid-cols-2 w-full"
              style={{ background: 'var(--color-bg-primary)', border: '1px solid var(--color-border)' }}>
              <TabsTrigger
                value="officer"
                className="font-mono text-xs data-[state=active]:text-accent-cyan"
                style={{ '--tw-bg-opacity': 1 } as React.CSSProperties}
              >
                Officer
              </TabsTrigger>
              <TabsTrigger
                value="analyst"
                className="font-mono text-xs data-[state=active]:text-accent-blue"
              >
                Analyst
              </TabsTrigger>
            </TabsList>

            <TabsContent value="officer" className="mt-4">
              <CredentialForm
                form={form}
                showPass={showPass}
                onTogglePass={() => setShowPass(p => !p)}
                loading={loading}
                onSubmit={d => handleLogin(d, 'officer')}
                accentColor="var(--color-accent-cyan)"
              />
            </TabsContent>

            <TabsContent value="analyst" className="mt-4">
              <CredentialForm
                form={form}
                showPass={showPass}
                onTogglePass={() => setShowPass(p => !p)}
                loading={loading}
                onSubmit={d => handleLogin(d, 'analyst')}
                accentColor="var(--color-accent-blue)"
              />
            </TabsContent>
          </Tabs>

          <p className="text-center font-mono text-[10px]" style={{ color: 'rgba(100,116,139,0.5)' }}>
            PROVENANCE v1.0 — Forensic Evidence Management Platform
          </p>
        </div>
      </motion.div>
    </div>
  )
}

interface CredentialFormProps {
  form: ReturnType<typeof useForm<FormData>>
  showPass: boolean
  onTogglePass: () => void
  loading: boolean
  onSubmit: (data: FormData) => void
  accentColor: string
}

function CredentialForm({ form, showPass, onTogglePass, loading, onSubmit, accentColor }: CredentialFormProps) {
  return (
    <form onSubmit={form.handleSubmit(onSubmit)} className="space-y-4">
      <div className="space-y-1.5">
        <Label className="font-mono text-xs text-text-muted tracking-wider">USERNAME</Label>
        <Input
          {...form.register('username')}
          placeholder="Enter username"
          autoComplete="username"
          className="font-mono bg-bg-primary border-border text-text-primary placeholder:text-text-muted focus:outline-none"
          style={{ '--tw-ring-color': accentColor } as React.CSSProperties}
        />
        {form.formState.errors.username && (
          <p className="text-critical text-xs font-mono">{form.formState.errors.username.message}</p>
        )}
      </div>

      <div className="space-y-1.5">
        <Label className="font-mono text-xs text-text-muted tracking-wider">PASSWORD</Label>
        <div className="relative">
          <Input
            {...form.register('password')}
            type={showPass ? 'text' : 'password'}
            placeholder="Enter password"
            autoComplete="current-password"
            className="pr-10 font-mono bg-bg-primary border-border text-text-primary placeholder:text-text-muted"
          />
          <button
            type="button"
            onClick={onTogglePass}
            className="absolute right-3 top-1/2 -translate-y-1/2 text-text-muted hover:text-text-primary transition-colors"
            aria-label={showPass ? 'Hide password' : 'Show password'}
          >
            {showPass ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
          </button>
        </div>
        {form.formState.errors.password && (
          <p className="text-critical text-xs font-mono">{form.formState.errors.password.message}</p>
        )}
      </div>

      <Button
        type="submit"
        disabled={loading}
        className="w-full btn-cyber font-mono text-xs tracking-wider"
      >
        {loading ? 'AUTHENTICATING...' : 'AUTHENTICATE →'}
      </Button>
    </form>
  )
}
