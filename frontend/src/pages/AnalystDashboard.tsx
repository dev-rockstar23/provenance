import { useQuery, useQueries, useMutation, useQueryClient } from '@tanstack/react-query'
import { useNavigate } from 'react-router-dom'
import { Database, ArrowLeftRight, Zap, BarChart3, Check, X } from 'lucide-react'
import { motion } from 'motion/react'
import { Button } from '@/components/ui/button'
import { Skeleton } from '@/components/ui/skeleton'
import { api } from '@/api'
import CountUp from '@/components/react-bits/CountUp/CountUp'
import SpotlightCard from '@/components/react-bits/SpotlightCard/SpotlightCard'
import { IntegrityBadge, CustodyBadge } from '@/components/shared/StatusBadge'
import { formatDateTime, truncateHash } from '@/lib/utils'
import { useCurrentUser } from '@/stores/authStore'
import { toast } from 'sonner'

export default function AnalystDashboard() {
  const navigate = useNavigate()
  const user = useCurrentUser()
  const queryClient = useQueryClient()

  const { data: incoming, isLoading: incomingLoading } = useQuery({
    queryKey: ['transfers-incoming'],
    queryFn: () => api.custody.getIncoming(),
    refetchInterval: 30_000,
  })

  const incomingEvidence = useQueries({
    queries: (incoming?.items ?? []).map(transfer => ({
      queryKey: ['evidence', transfer.evidence_id],
      queryFn: () => api.evidence.getById(transfer.evidence_id),
    })),
  })

  const { data: evidence } = useQuery({
    queryKey: ['evidence', {}],
    queryFn: () => api.evidence.list({ page_size: 5 }),
  })

  const { data: reports } = useQuery({
    queryKey: ['reports'],
    queryFn: () => api.reports.list(),
  })

  const acceptMutation = useMutation({
    mutationFn: (id: string) => api.custody.accept(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['transfers-incoming'] })
      queryClient.invalidateQueries({ queryKey: ['evidence'] })
      toast.success('Transfer accepted — evidence now in your custody')
    },
  })

  const rejectMutation = useMutation({
    mutationFn: (id: string) => api.custody.reject(id, { reason: 'Rejected from dashboard' }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['transfers-incoming'] })
      toast.info('Transfer rejected')
    },
  })

  return (
    <div className="p-6 space-y-6">
      <div>
        <h1 className="font-mono text-xl font-semibold text-text-primary tracking-widest">FORENSIC ANALYST CONSOLE</h1>
        <p className="font-mono text-xs text-text-muted mt-0.5">Welcome, {user.username}</p>
      </div>

      {/* Stats */}
      <div className="grid grid-cols-4 gap-4">
        {[
          { label: 'IN CUSTODY',       value: evidence?.items.filter(e => e.current_custodian === user.id).length ?? 0, icon: Database,      color: '#00D1FF' },
          { label: 'PENDING INCOMING', value: incoming?.items.length ?? 0,                                               icon: ArrowLeftRight, color: '#F59E0B' },
          { label: 'REPORTS',          value: reports?.total ?? 0,                                                       icon: BarChart3,     color: '#8B5CF6' },
          { label: 'EVIDENCE ITEMS',   value: evidence?.total ?? 0,                                                      icon: Zap,           color: '#22C55E' },
        ].map((stat, i) => (
          <motion.div key={stat.label} initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: i * 0.07 }}>
            <SpotlightCard className="panel p-4 h-24 flex flex-col justify-between" spotlightColor={stat.color} spotlightSize={100} intensity={0.1}>
              <stat.icon className="w-4 h-4" style={{ color: stat.color }} />
              <div>
                <div className="font-mono text-2xl font-bold" style={{ color: stat.color }}>
                  <CountUp to={stat.value} duration={1.2} />
                </div>
                <p className="text-text-muted text-[10px] font-mono tracking-wider">{stat.label}</p>
              </div>
            </SpotlightCard>
          </motion.div>
        ))}
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
        {/* Incoming transfers */}
        <div className="panel p-4 space-y-3">
          <h2 className="section-heading mb-0 flex items-center gap-2">
            INCOMING TRANSFERS
            {incoming && incoming.items.length > 0 && (
              <span className="px-1.5 py-0.5 rounded-full bg-warning/20 text-warning text-[10px] font-mono">{incoming.items.length}</span>
            )}
          </h2>
          {incomingLoading ? <div className="space-y-2">{[0,1].map(i => <Skeleton key={i} className="h-20 bg-bg-surface/50" />)}</div>
            : !incoming?.items.length ? (
              <p className="text-text-muted font-mono text-xs text-center py-6">No pending incoming transfers</p>
            ) : incoming.items.map((transfer, index) => (
              <motion.div key={transfer.id} initial={{ opacity: 0 }} animate={{ opacity: 1 }}
                className="p-3 rounded bg-bg-elevated border border-warning/20 space-y-2">
                <div className="flex items-center justify-between">
                  <CustodyBadge status={transfer.status} />
                  <span className="font-mono text-[10px] text-text-muted">{formatDateTime(transfer.initiated_at)}</span>
                </div>
                <p className="font-mono text-xs text-text-primary">From: {transfer.from_custodian_user?.username ?? '?'}</p>
                <p className="font-mono text-xs text-accent-cyan">
                  File: {incomingEvidence[index]?.data?.original_filename ?? 'Loading evidence file…'}
                </p>
                <p className="font-mono text-xs text-text-muted">{transfer.transfer_reason}</p>
                <div className="flex gap-2">
                  <Button size="sm" onClick={() => acceptMutation.mutate(transfer.id)} disabled={acceptMutation.isPending}
                    className="btn-cyber border-verified/40 text-verified hover:bg-verified/10 font-mono text-[10px]">
                    <Check className="w-3 h-3 mr-1" /> Accept
                  </Button>
                  <Button size="sm" variant="outline" onClick={() => rejectMutation.mutate(transfer.id)} disabled={rejectMutation.isPending}
                    className="border-critical/30 text-critical hover:bg-critical/10 font-mono text-[10px]">
                    <X className="w-3 h-3 mr-1" /> Reject
                  </Button>
                </div>
              </motion.div>
            ))
          }
        </div>

        {/* Evidence in view */}
        <div className="panel p-4 space-y-3">
          <div className="flex items-center justify-between">
            <h2 className="section-heading mb-0">EVIDENCE REGISTRY</h2>
            <Button variant="ghost" size="sm" onClick={() => navigate('/evidence')} className="text-accent-cyan font-mono text-xs">View all →</Button>
          </div>
          {evidence?.items.map((ev, i) => (
            <motion.div key={ev.id} initial={{ opacity: 0 }} animate={{ opacity: 1 }} transition={{ delay: i * 0.04 }}
              className="flex items-center justify-between p-2.5 rounded bg-bg-elevated border border-border/40 hover:border-accent-cyan/20 transition-colors cursor-pointer"
              onClick={() => navigate(`/evidence/${ev.id}`)}>
              <div className="min-w-0 flex-1">
                <p className="font-mono text-xs text-text-primary truncate">{ev.original_filename}</p>
                <p className="font-mono text-[10px] text-text-code">{truncateHash(ev.sha256_hash, 16)}</p>
              </div>
              <div className="flex items-center gap-2 flex-shrink-0">
                <IntegrityBadge status={ev.integrity_status} />
                <Button size="sm" variant="ghost" onClick={e => { e.stopPropagation(); navigate(`/evidence/${ev.id}/verify`) }}
                  className="text-accent-cyan hover:bg-accent-cyan/10 p-1">
                  <Zap className="w-3 h-3" />
                </Button>
              </div>
            </motion.div>
          ))}
        </div>
      </div>
    </div>
  )
}
