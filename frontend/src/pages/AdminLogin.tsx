/**
 * Admin login — username + password, same as officer/analyst.
 * Accessed at /admin
 */
import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { z } from 'zod'
import { Shield, Lock, Eye, EyeOff } from 'lucide-react'
import { motion } from 'motion/react'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { useAuth } from '@/stores/authStore'
import { api } from '@/api'
import Radar from '@/components/react-bits/Radar/Radar'

const schema = z.object({
  username: z.string().min(1, 'Username is required'),
  password: z.string().min(1, 'Password is required'),
})
type FormData = z.infer<typeof schema>

export default function AdminLogin() {
  const navigate = useNavigate()
  const { setUser } = useAuth()

  const [showPass, setShowPass] = useState(false)
  const [error, setError]       = useState<string | null>(null)
  const [loading, setLoading]   = useState(false)

  const form = useForm<FormData>({ resolver: zodResolver(schema) })

  async function handleLogin(data: FormData) {
    setError(null)
    setLoading(true)
    try {
      const res = await api.auth.login({ username: data.username, password: data.password })
      if (res.user.role !== 'admin') {
        setError('This login is for admins only. Use /login for officer or analyst.')
        return
      }
      setUser(res.user)
      navigate('/admin/dashboard', { replace: true })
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
      <Radar
        className="absolute inset-0 z-0"
        color="#8B5CF6"
        backgroundColor="transparent"
        mode="sweep"
        speed={1.2}
        ringCount={5}
        glow={0.4}
        opacity={0.2}
        mouseInteraction
        intro
      />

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
                style={{ background: 'rgba(139,92,246,0.1)', border: '1px solid rgba(139,92,246,0.3)' }}>
                <Shield className="w-5 h-5 text-accent-violet" />
              </div>
            </div>
            <h1 className="font-mono text-xl font-semibold text-accent-violet tracking-widest">
              ADMIN ACCESS
            </h1>
            <p className="text-text-muted text-xs font-mono">
              Enter your admin credentials
            </p>
          </div>

          {/* Error */}
          {error && (
            <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }}
              className="flex items-center gap-2 px-3 py-2 rounded"
              style={{ background: 'rgba(239,68,68,0.1)', border: '1px solid rgba(239,68,68,0.3)' }}>
              <Lock className="w-3 h-3 text-critical flex-shrink-0" />
              <p className="text-critical text-xs font-mono">{error}</p>
            </motion.div>
          )}

          {/* Form */}
          <form onSubmit={form.handleSubmit(handleLogin)} className="space-y-4">
            <div className="space-y-1.5">
              <Label className="font-mono text-xs text-text-muted tracking-wider">USERNAME</Label>
              <Input
                {...form.register('username')}
                placeholder="Admin username"
                autoComplete="username"
                className="font-mono bg-bg-primary border-border text-text-primary placeholder:text-text-muted"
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
                  placeholder="Admin password"
                  autoComplete="current-password"
                  className="pr-10 font-mono bg-bg-primary border-border text-text-primary placeholder:text-text-muted"
                />
                <button
                  type="button"
                  onClick={() => setShowPass(p => !p)}
                  className="absolute right-3 top-1/2 -translate-y-1/2 text-text-muted hover:text-text-primary transition-colors"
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
              className="w-full font-mono text-xs tracking-wider btn-cyber"
              style={{ borderColor: 'rgba(139,92,246,0.5)', color: 'var(--color-accent-violet)' }}
            >
              {loading ? 'AUTHENTICATING...' : 'LOGIN →'}
            </Button>
          </form>

          <p className="text-center font-mono text-[10px]" style={{ color: 'rgba(100,116,139,0.4)' }}>
            PROVENANCE v1.0 — Admin Panel
          </p>
        </div>
      </motion.div>
    </div>
  )
}
