/**
 * Admin login — step 1 of mobile-number OTP auth.
 * Entering the registered mobile number sends an OTP; verification
 * happens at /admin/otp-verify (AdminOTPVerify.tsx).
 * Accessed at /admin
 */
import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { z } from 'zod'
import { Lock } from 'lucide-react'
import { motion } from 'motion/react'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { api } from '@/api'
import Radar from '@/components/react-bits/Radar/Radar'

const schema = z.object({
  mobile_number: z.string().regex(/^\d{10}$/, 'Enter a valid 10-digit mobile number'),
})
type FormData = z.infer<typeof schema>

export default function AdminLogin() {
  const navigate = useNavigate()

  const [error, setError]       = useState<string | null>(null)
  const [loading, setLoading]   = useState(false)

  const form = useForm<FormData>({ resolver: zodResolver(schema) })

  async function handleSendOTP(data: FormData) {
    setError(null)
    setLoading(true)
    try {
      await api.auth.adminOTPRequest({ mobile_number: data.mobile_number })
      navigate('/admin/otp-verify', { state: { mobile: data.mobile_number } })
    } catch (err: unknown) {
      const msg = err && typeof err === 'object' && 'message' in err
        ? (err as { message: string }).message
        : 'Failed to send OTP'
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
              <img
                src="/Provenance-Shield-Tech-Logo-p.png"
                alt="Provenance logo"
                className="w-10 h-10 object-contain"
              />
            </div>
            <h1 className="font-mono text-xl font-semibold text-accent-violet tracking-widest">
              Provenance
            </h1>
            <p className="text-text-muted text-xs font-mono">
              Admin access — enter your registered mobile number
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
          <form onSubmit={form.handleSubmit(handleSendOTP)} className="space-y-4">
            <div className="space-y-1.5">
              <Label className="font-mono text-xs text-text-muted tracking-wider">MOBILE NUMBER</Label>
              <Input
                {...form.register('mobile_number')}
                type="tel"
                inputMode="numeric"
                placeholder="10-digit mobile number"
                autoComplete="tel"
                className="font-mono bg-bg-primary border-border text-text-primary placeholder:text-text-muted"
              />
              {form.formState.errors.mobile_number && (
                <p className="text-critical text-xs font-mono">{form.formState.errors.mobile_number.message}</p>
              )}
            </div>

            <Button
              type="submit"
              disabled={loading}
              className="w-full font-mono text-xs tracking-wider btn-cyber"
              style={{ borderColor: 'rgba(139,92,246,0.5)', color: 'var(--color-accent-violet)' }}
            >
              {loading ? 'SENDING...' : 'SEND OTP →'}
            </Button>
          </form>

          <p className="text-center font-mono text-[10px]" style={{ color: 'rgba(100,116,139,0.4)' }}>
            Provenance v1.0 — Admin Panel
          </p>
        </div>
      </motion.div>
    </div>
  )
}
