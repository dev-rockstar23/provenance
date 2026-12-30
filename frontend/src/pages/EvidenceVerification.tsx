import { useState } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { Zap, CheckCircle2, AlertTriangle, ArrowLeft } from 'lucide-react'
import { motion, AnimatePresence } from 'motion/react'
import { Button } from '@/components/ui/button'
import { Skeleton } from '@/components/ui/skeleton'
import { api } from '@/api'
import DecryptedText from '@/components/react-bits/DecryptedText/DecryptedText'
import ElectricBorder from '@/components/react-bits/ElectricBorder/ElectricBorder'
import GlitchText from '@/components/react-bits/GlitchText/GlitchText'
import ShinyText from '@/components/react-bits/ShinyText/ShinyText'
import Scanner from '@/components/react-bits/Scanner/Scanner'
import HashDisplay from '@/components/shared/HashDisplay'
import { formatDateTime, formatBytes } from '@/lib/utils'
import { cn } from '@/lib/utils'

type VerifyState = 'idle' | 'running' | 'pass' | 'fail' | 'error'

export default function EvidenceVerification() {
  const { id } = useParams<{ id: string }>()
  const navigate = useNavigate()
  const queryClient = useQueryClient()

  const [verifyState, setVerifyState] = useState<VerifyState>('idle')
  const [verifyResult, setVerifyResult] = useState<{
    computed_hash: string
    baseline_hash: string
    matches: boolean
  } | null>(null)

  const { data: evidence, isLoading } = useQuery({
    queryKey: ['evidence', id],
    queryFn: () => api.evidence.getById(id!),
    enabled: !!id,
  })

  const { data: verifications } = useQuery({
    queryKey: ['evidence-verifications', id],
    queryFn: () => api.evidence.getVerifications(id!),
    enabled: !!id,
  })

  const verifyMutation = useMutation({
    mutationFn: () => api.evidence.verify(id!),
    onMutate: () => setVerifyState('running'),
    onSuccess: (result) => {
      setVerifyResult({
        computed_hash: result.computed_hash,
        baseline_hash: result.baseline_hash,
        matches: result.matches,
      })
      setVerifyState(result.result === 'pass' ? 'pass' : 'fail')
      queryClient.invalidateQueries({ queryKey: ['evidence', id] })
      queryClient.invalidateQueries({ queryKey: ['evidence-verifications', id] })
    },
    onError: () => setVerifyState('error'),
  })

  if (isLoading) {
    return (
      <div className="p-6 space-y-4">
        <Skeleton className="h-8 w-64 bg-bg-surface/50" />
        <div className="grid grid-cols-3 gap-6">
          {[0,1,2].map(i => <Skeleton key={i} className="h-64 bg-bg-surface/50" />)}
        </div>
      </div>
    )
  }

  if (!evidence) {
    return (
      <div className="p-6 text-center">
        <p className="text-text-muted font-mono">Evidence not found</p>
      </div>
    )
  }

  const isRunning = verifyState === 'running'
  const borderColor = verifyState === 'pass' ? '#22C55E' : verifyState === 'fail' ? '#EF4444' : '#00D1FF'

  return (
    <div className="relative p-6 space-y-6">
      {/* Scanner overlay during verification */}
      <AnimatePresence>
        {isRunning && (
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            className="fixed inset-0 z-20 pointer-events-none"
          >
            <Scanner
              className="absolute inset-0"
              color1="#00D1FF"
              opacity={0.08}
              speed={2}
            />
          </motion.div>
        )}
      </AnimatePresence>

      {/* Back + header */}
      <div className="flex items-center gap-3">
        <button
          onClick={() => navigate(`/evidence/${id}`)}
          className="flex items-center gap-1.5 text-text-muted hover:text-accent-cyan transition-colors font-mono text-xs"
        >
          <ArrowLeft className="w-3.5 h-3.5" />
          Back to Evidence
        </button>
        <span className="text-text-muted/40">·</span>
        <span className="font-mono text-xs text-text-muted">{evidence.original_filename}</span>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">

        {/* Left — Evidence info */}
        <div className="panel p-5 space-y-4">
          <h2 className="font-mono text-xs text-text-muted tracking-widest uppercase">Evidence Information</h2>
          <div className="space-y-3">
            <div>
              <p className="text-[10px] font-mono text-text-muted tracking-wider mb-1">FILENAME</p>
              <p className="font-mono text-sm text-text-primary break-all">{evidence.original_filename}</p>
            </div>
            <div>
              <p className="text-[10px] font-mono text-text-muted tracking-wider mb-1">SIZE</p>
              <p className="font-mono text-sm text-text-muted">{formatBytes(evidence.file_size)}</p>
            </div>
            <div>
              <p className="text-[10px] font-mono text-text-muted tracking-wider mb-1">REGISTERED</p>
              <p className="font-mono text-sm text-text-muted">{formatDateTime(evidence.registered_at)}</p>
            </div>
            <HashDisplay
              hash={evidence.sha256_hash}
              status={evidence.integrity_status}
              label="BASELINE SHA-256 FINGERPRINT"
            />
          </div>
        </div>

        {/* Centre — Verification engine */}
        <div className="panel p-5 space-y-5 flex flex-col">
          <h2 className="font-mono text-xs text-text-muted tracking-widest uppercase">
            Integrity Verification Engine
          </h2>

          <ElectricBorder
            color={borderColor}
            glowColor={borderColor}
            active={verifyState !== 'idle'}
            arcs={verifyState === 'running' ? 6 : 2}
            intensity={verifyState === 'running' ? 0.8 : 0.4}
            speed={verifyState === 'running' ? 1.5 : 0.5}
            chaos={verifyState === 'running' ? 0.6 : 0.2}
            borderRadius={8}
            className="flex-1 rounded-lg overflow-hidden"
          >
            <div className="h-full min-h-48 bg-bg-primary/50 p-5 flex flex-col items-center justify-center gap-4">

              {verifyState === 'idle' && (
                <div className="text-center space-y-3">
                  <Zap className="w-10 h-10 text-accent-cyan/40 mx-auto" />
                  <p className="font-mono text-xs text-text-muted">Ready to verify evidence integrity</p>
                </div>
              )}

              {verifyState === 'running' && (
                <motion.div
                  initial={{ opacity: 0 }}
                  animate={{ opacity: 1 }}
                  className="text-center space-y-3 w-full"
                >
                  <p className="font-mono text-xs text-accent-cyan tracking-wider">
                    <DecryptedText
                      text="READING EVIDENCE FROM VAULT..."
                      speed={40}
                      sequential
                      revealDirection="start"
                      animateOn="view"
                      className="text-accent-cyan"
                    />
                  </p>
                  <p className="font-mono text-xs text-accent-cyan/60">
                    <DecryptedText
                      text="DECRYPTING AES-256-GCM..."
                      speed={30}
                      sequential
                      revealDirection="start"
                      animateOn="view"
                      className="text-accent-cyan/60"
                    />
                  </p>
                  <p className="font-mono text-xs text-accent-cyan/40">
                    <DecryptedText
                      text="COMPUTING SHA-256 FINGERPRINT..."
                      speed={25}
                      sequential
                      revealDirection="start"
                      animateOn="view"
                      className="text-accent-cyan/40"
                    />
                  </p>
                </motion.div>
              )}

              {(verifyState === 'pass' || verifyState === 'fail') && verifyResult && (
                <motion.div
                  initial={{ opacity: 0, scale: 0.95 }}
                  animate={{ opacity: 1, scale: 1 }}
                  className="text-center space-y-4 w-full"
                >
                  {verifyState === 'pass' ? (
                    <>
                      <CheckCircle2 className="w-10 h-10 text-verified mx-auto" />
                      <ShinyText
                        text="INTEGRITY VERIFIED"
                        color="#22C55E"
                        shineColor="#86efac"
                        glow={0.4}
                        trigger="loop"
                        className="font-mono text-lg font-semibold tracking-widest"
                      />
                    </>
                  ) : (
                    <>
                      <AlertTriangle className="w-10 h-10 text-critical mx-auto" />
                      <GlitchText
                        mode="rgb"
                        trigger="always"
                        speed={1}
                        intensity={0.6}
                        color="#EF4444"
                        className="font-mono text-lg font-semibold tracking-widest"
                      >
                        INTEGRITY COMPROMISED
                      </GlitchText>
                    </>
                  )}

                  {/* Computed hash reveal */}
                  <div className="space-y-1">
                    <p className="text-[10px] font-mono text-text-muted tracking-wider">COMPUTED HASH:</p>
                    <div
                      className={cn(
                        'px-2 py-1.5 rounded bg-bg-primary border font-mono text-[11px] tracking-wider break-all',
                        verifyState === 'pass' ? 'border-verified/30 text-verified' : 'border-critical/30 text-critical',
                      )}
                    >
                      <DecryptedText
                        text={verifyResult.computed_hash}
                        speed={3}
                        sequential
                        revealDirection="start"
                        animateOn="view"
                        className={verifyState === 'pass' ? 'text-verified' : 'text-critical'}
                      />
                    </div>
                  </div>
                </motion.div>
              )}

              {verifyState === 'error' && (
                <div className="text-center space-y-2">
                  <AlertTriangle className="w-8 h-8 text-warning mx-auto" />
                  <p className="font-mono text-xs text-warning">Verification error — could not read evidence file</p>
                </div>
              )}
            </div>
          </ElectricBorder>

          <Button
            onClick={() => verifyMutation.mutate()}
            disabled={isRunning}
            className={cn(
              'w-full font-mono text-xs tracking-wider border transition-all',
              isRunning
                ? 'border-accent-cyan/30 text-accent-cyan/50 cursor-not-allowed bg-transparent'
                : 'btn-cyber',
            )}
          >
            {isRunning ? 'VERIFYING...' : 'RUN INTEGRITY CHECK →'}
          </Button>
        </div>

        {/* Right — Verification history */}
        <div className="panel p-5 space-y-3">
          <h2 className="font-mono text-xs text-text-muted tracking-widest uppercase">
            Verification History
          </h2>
          {!verifications?.length ? (
            <div className="text-center py-8">
              <Zap className="w-8 h-8 text-text-muted/20 mx-auto mb-2" />
              <p className="text-text-muted font-mono text-xs">No verifications performed yet</p>
            </div>
          ) : (
            <div className="space-y-2">
              {verifications.map((check, i) => (
                <motion.div
                  key={check.id}
                  initial={{ opacity: 0, x: 8 }}
                  animate={{ opacity: 1, x: 0 }}
                  transition={{ delay: i * 0.05 }}
                  className={cn(
                    'p-3 rounded border font-mono text-xs space-y-1',
                    check.result === 'pass'
                      ? 'bg-verified/5 border-verified/20'
                      : 'bg-critical/5 border-critical/20',
                  )}
                >
                  <div className="flex items-center justify-between">
                    <span className={check.result === 'pass' ? 'text-verified' : 'text-critical'}>
                      {check.result === 'pass' ? '✓ PASS' : '✗ FAIL'}
                    </span>
                    <span className="text-text-muted text-[10px]">{formatDateTime(check.performed_at)}</span>
                  </div>
                  <p className="text-text-muted text-[10px]">
                    By: {check.performed_by_user?.username ?? check.performed_by.slice(0, 8)}
                  </p>
                  <p className="text-text-code text-[10px] truncate" title={check.calculated_hash}>
                    {check.calculated_hash.slice(0, 24)}...
                  </p>
                </motion.div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  )
}
