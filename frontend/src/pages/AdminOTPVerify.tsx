import { useState, useRef, useEffect } from 'react'
import { useNavigate, useLocation } from 'react-router-dom'
import { motion } from 'motion/react'
import { Shield, RefreshCw } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Progress } from '@/components/ui/progress'
import { useAuth } from '@/stores/authStore'
import { api } from '@/api'
import Radar from '@/components/react-bits/Radar/Radar'
import { cn } from '@/lib/utils'

const OTP_EXPIRY_SECONDS = 300 // 5 minutes
const MAX_ATTEMPTS = 3

export default function AdminOTPVerify() {
  const navigate = useNavigate()
  const location = useLocation()
  const { setUser } = useAuth()

  const mobile = (location.state as { mobile?: string })?.mobile ?? ''
  const [digits, setDigits] = useState(['', '', '', '', '', ''])
  const [error, setError] = useState<string | null>(null)
  const [loading, setLoading] = useState(false)
  const [attemptsLeft, setAttemptsLeft] = useState(MAX_ATTEMPTS)
  const [timeLeft, setTimeLeft] = useState(OTP_EXPIRY_SECONDS)
  const [resending, setResending] = useState(false)

  const inputRefs = useRef<Array<HTMLInputElement | null>>([])

  // Countdown timer
  useEffect(() => {
    const interval = setInterval(() => {
      setTimeLeft(t => {
        if (t <= 0) { clearInterval(interval); return 0 }
        return t - 1
      })
    }, 1000)
    return () => clearInterval(interval)
  }, [])

  // Auto-focus first input
  useEffect(() => { inputRefs.current[0]?.focus() }, [])

  const minutes = Math.floor(timeLeft / 60)
  const seconds = timeLeft % 60
  const progress = (timeLeft / OTP_EXPIRY_SECONDS) * 100

  function handleDigitChange(index: number, value: string) {
    const sanitized = value.replace(/\D/g, '').slice(-1)
    const newDigits = [...digits]
    newDigits[index] = sanitized
    setDigits(newDigits)
    if (sanitized && index < 5) {
      inputRefs.current[index + 1]?.focus()
    }
    // Auto-submit when all 6 filled
    if (sanitized && index === 5) {
      const otp = [...newDigits.slice(0, 5), sanitized].join('')
      if (otp.length === 6) handleVerify(otp)
    }
  }

  function handleKeyDown(index: number, e: React.KeyboardEvent) {
    if (e.key === 'Backspace' && !digits[index] && index > 0) {
      inputRefs.current[index - 1]?.focus()
    }
  }

  function handlePaste(e: React.ClipboardEvent) {
    e.preventDefault()
    const pasted = e.clipboardData.getData('text').replace(/\D/g, '').slice(0, 6)
    if (!pasted) return
    const newDigits = pasted.split('').concat(Array(6).fill('')).slice(0, 6)
    setDigits(newDigits)
    if (pasted.length === 6) handleVerify(pasted)
    else inputRefs.current[pasted.length]?.focus()
  }

  async function handleVerify(otp?: string) {
    const code = otp ?? digits.join('')
    if (code.length !== 6) return
    setError(null)
    setLoading(true)
    try {
      const res = await api.auth.adminOTPVerify({ mobile_number: mobile, otp: code })
      setUser(res.user)
      navigate('/admin/dashboard', { replace: true })
    } catch (err: unknown) {
      const msg = err && typeof err === 'object' && 'message' in err ? (err as { message: string }).message : 'Invalid OTP'
      setError(msg)
      setAttemptsLeft(a => a - 1)
      setDigits(['', '', '', '', '', ''])
      inputRefs.current[0]?.focus()
    } finally {
      setLoading(false)
    }
  }

  async function handleResend() {
    if (timeLeft > 0 || resending) return
    setResending(true)
    try {
      await api.auth.adminOTPRequest({ mobile_number: mobile })
      setTimeLeft(OTP_EXPIRY_SECONDS)
      setAttemptsLeft(MAX_ATTEMPTS)
      setError(null)
      setDigits(['', '', '', '', '', ''])
      inputRefs.current[0]?.focus()
    } catch (err: unknown) {
      const msg = err && typeof err === 'object' && 'message' in err ? (err as { message: string }).message : 'Failed to resend'
      setError(msg)
    } finally {
      setResending(false)
    }
  }

  return (
    <div className="fixed inset-0 flex items-center justify-center overflow-hidden bg-bg-primary">
      {/* Radar background */}
      <Radar
        className="absolute inset-0 z-0"
        color="#8B5CF6"
        backgroundColor="transparent"
        mode="sweep"
        speed={1.2}
        ringCount={5}
        glow={0.4}
        opacity={0.25}
        mouseInteraction
        intro
      />

      <motion.div
        initial={{ opacity: 0, scale: 0.96, y: 16 }}
        animate={{ opacity: 1, scale: 1, y: 0 }}
        transition={{ duration: 0.4, ease: [0.4, 0, 0.2, 1] }}
        className="relative z-10 w-full max-w-sm mx-4"
      >
        <div className="glass-card p-8 space-y-6">
          {/* Header */}
          <div className="text-center space-y-2">
            <div className="w-12 h-12 mx-auto rounded-full bg-accent-violet/10 border border-accent-violet/30 flex items-center justify-center">
              <Shield className="w-6 h-6 text-accent-violet" />
            </div>
            <h1 className="font-mono text-lg font-semibold text-text-primary tracking-widest">
              OTP VERIFICATION
            </h1>
            <p className="text-text-muted text-xs font-mono">
              Enter the 6-digit code sent to
            </p>
            <p className="text-accent-violet text-sm font-mono font-semibold">
              +91 {mobile.replace(/(\d{5})(\d{5})/, '$1 $2')}
            </p>
          </div>

          {/* Error */}
          {error && (
            <motion.div
              initial={{ opacity: 0, y: -4 }}
              animate={{ opacity: 1, y: 0 }}
              className="px-3 py-2 rounded bg-critical/10 border border-critical/30"
            >
              <p className="text-critical text-xs font-mono text-center">{error}</p>
            </motion.div>
          )}

          {/* 6-digit input */}
          <div className="flex gap-2 justify-center" onPaste={handlePaste}>
            {digits.map((d, i) => (
              <input
                key={i}
                ref={el => { inputRefs.current[i] = el }}
                type="text"
                inputMode="numeric"
                maxLength={1}
                value={d}
                onChange={e => handleDigitChange(i, e.target.value)}
                onKeyDown={e => handleKeyDown(i, e)}
                disabled={loading || attemptsLeft === 0}
                className={cn(
                  'w-10 h-12 text-center font-mono text-xl font-semibold rounded border',
                  'bg-bg-primary text-text-primary transition-all duration-150',
                  'focus:outline-none focus:ring-2',
                  error
                    ? 'border-critical focus:border-critical focus:ring-critical/20'
                    : 'border-border focus:border-accent-violet focus:ring-accent-violet/20',
                  d && !error && 'border-accent-violet/50 text-accent-violet',
                )}
                aria-label={`OTP digit ${i + 1}`}
              />
            ))}
          </div>

          {/* Timer */}
          <div className="space-y-2">
            <div className="flex justify-between text-xs font-mono text-text-muted">
              <span>Expires in</span>
              <span className={timeLeft < 60 ? 'text-warning' : 'text-text-muted'}>
                {String(minutes).padStart(2, '0')}:{String(seconds).padStart(2, '0')}
              </span>
            </div>
            <Progress
              value={progress}
              className="h-1 bg-bg-primary"
            />
          </div>

          {/* Attempts */}
          {attemptsLeft < MAX_ATTEMPTS && (
            <p className={cn('text-xs font-mono text-center', attemptsLeft === 1 ? 'text-critical' : 'text-warning')}>
              {attemptsLeft} attempt{attemptsLeft !== 1 ? 's' : ''} remaining
            </p>
          )}

          {/* Resend */}
          <div className="text-center">
            <button
              onClick={handleResend}
              disabled={timeLeft > 0 || resending}
              className={cn(
                'flex items-center gap-1.5 mx-auto text-xs font-mono transition-colors',
                timeLeft > 0 || resending
                  ? 'text-text-muted/40 cursor-not-allowed'
                  : 'text-accent-violet hover:text-accent-violet/80',
              )}
            >
              <RefreshCw className={cn('w-3 h-3', resending && 'animate-spin')} />
              {resending ? 'Sending...' : timeLeft > 0 ? 'Resend OTP' : 'Resend OTP'}
            </button>
          </div>

          <Button
            onClick={() => handleVerify()}
            disabled={loading || digits.join('').length !== 6 || attemptsLeft === 0}
            className="w-full btn-cyber font-mono text-xs tracking-wider border-accent-violet/40 text-accent-violet hover:bg-accent-violet/10"
          >
            {loading ? 'VERIFYING...' : 'VERIFY OTP →'}
          </Button>
        </div>
      </motion.div>
    </div>
  )
}
