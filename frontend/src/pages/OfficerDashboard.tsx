import { useQuery } from '@tanstack/react-query'
import { useNavigate } from 'react-router-dom'
import { FolderOpen, Database, ArrowLeftRight, Plus } from 'lucide-react'
import { motion } from 'motion/react'
import { Button } from '@/components/ui/button'
import { Skeleton } from '@/components/ui/skeleton'
import { api } from '@/api'
import CountUp from '@/components/react-bits/CountUp/CountUp'
import SpotlightCard from '@/components/react-bits/SpotlightCard/SpotlightCard'
import { IntegrityBadge, CaseBadge } from '@/components/shared/StatusBadge'
import { formatDate, formatBytes, truncateHash } from '@/lib/utils'
import { useCurrentUser } from '@/stores/authStore'

export default function OfficerDashboard() {
  const navigate = useNavigate()
  const user = useCurrentUser()

  const { data: cases, isLoading: casesLoading } = useQuery({
    queryKey: ['cases'],
    queryFn: () => api.cases.list(),
  })

  const { data: evidence, isLoading: evLoading } = useQuery({
    queryKey: ['evidence', {}],
    queryFn: () => api.evidence.list({ page_size: 5 }),
  })

  const { data: outgoing } = useQuery({
    queryKey: ['transfers-outgoing'],
    queryFn: () => api.custody.getOutgoing(),
  })

  const openCases = cases?.items.filter(c => c.status === 'open').length ?? 0

  return (
    <div className="p-6 space-y-6">
      {/* Header */}
      <div>
        <h1 className="font-mono text-xl font-semibold text-text-primary tracking-widest">INVESTIGATOR CONSOLE</h1>
        <p className="font-mono text-xs text-text-muted mt-0.5">Welcome, {user.username}</p>
      </div>

      {/* Stats row */}
      <div className="grid grid-cols-3 gap-4">
        {[
          { label: 'OPEN CASES',         value: openCases,                            icon: FolderOpen,     color: '#00D1FF' },
          { label: 'EVIDENCE ITEMS',      value: evidence?.total ?? 0,                 icon: Database,       color: '#2979FF' },
          { label: 'PENDING TRANSFERS',   value: outgoing?.items.filter(t => t.status === 'pending').length ?? 0, icon: ArrowLeftRight, color: '#F59E0B' },
        ].map((stat, i) => (
          <motion.div key={stat.label} initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: i * 0.08 }}>
            <SpotlightCard className="panel p-4 h-24 flex flex-col justify-between" spotlightColor={stat.color} spotlightSize={120} intensity={0.1}>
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
        {/* Recent cases */}
        <div className="panel p-4 space-y-3">
          <div className="flex items-center justify-between">
            <h2 className="section-heading mb-0">RECENT CASES</h2>
            <Button variant="ghost" size="sm" onClick={() => navigate('/cases')} className="text-accent-cyan font-mono text-xs">View all →</Button>
          </div>
          {casesLoading ? <div className="space-y-2">{[0,1,2].map(i => <Skeleton key={i} className="h-14 bg-bg-surface/50" />)}</div>
            : cases?.items.slice(0, 4).map((c, i) => (
              <motion.div key={c.id} initial={{ opacity: 0 }} animate={{ opacity: 1 }} transition={{ delay: i * 0.05 }}
                className="flex items-center justify-between p-2.5 rounded bg-bg-elevated border border-border/40 hover:border-accent-cyan/20 transition-colors cursor-pointer"
                onClick={() => navigate('/cases')}>
                <div>
                  <p className="font-mono text-xs text-text-primary">{c.case_reference}</p>
                  <p className="font-mono text-[10px] text-text-muted truncate max-w-48">{c.title}</p>
                </div>
                <CaseBadge status={c.status} />
              </motion.div>
            ))}
          <Button onClick={() => navigate('/cases')} variant="outline" size="sm" className="w-full border-dashed border-border/50 text-text-muted font-mono text-xs hover:border-accent-cyan/30">
            <Plus className="w-3.5 h-3.5 mr-1.5" /> New Case
          </Button>
        </div>

        {/* Recent evidence */}
        <div className="panel p-4 space-y-3">
          <div className="flex items-center justify-between">
            <h2 className="section-heading mb-0">RECENT EVIDENCE</h2>
            <Button variant="ghost" size="sm" onClick={() => navigate('/evidence')} className="text-accent-cyan font-mono text-xs">View all →</Button>
          </div>
          {evLoading ? <div className="space-y-2">{[0,1,2].map(i => <Skeleton key={i} className="h-14 bg-bg-surface/50" />)}</div>
            : evidence?.items.slice(0, 4).map((ev, i) => (
              <motion.div key={ev.id} initial={{ opacity: 0 }} animate={{ opacity: 1 }} transition={{ delay: i * 0.05 }}
                className="flex items-center justify-between p-2.5 rounded bg-bg-elevated border border-border/40 hover:border-accent-cyan/20 transition-colors cursor-pointer"
                onClick={() => navigate(`/evidence/${ev.id}`)}>
                <div className="min-w-0 flex-1">
                  <p className="font-mono text-xs text-text-primary truncate">{ev.original_filename}</p>
                  <p className="font-mono text-[10px] text-text-code">{truncateHash(ev.sha256_hash, 16)}</p>
                </div>
                <IntegrityBadge status={ev.integrity_status} />
              </motion.div>
            ))}
          <Button onClick={() => navigate('/evidence/register')} variant="outline" size="sm" className="w-full border-dashed border-border/50 text-text-muted font-mono text-xs hover:border-accent-cyan/30">
            <Plus className="w-3.5 h-3.5 mr-1.5" /> Register Evidence
          </Button>
        </div>
      </div>
    </div>
  )
}
