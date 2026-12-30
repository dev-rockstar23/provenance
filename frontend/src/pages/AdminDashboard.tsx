import { useQuery } from '@tanstack/react-query'
import { Shield, Users, FolderOpen, Database, AlertTriangle, ArrowLeftRight, CheckCircle, Link2 } from 'lucide-react'
import { motion } from 'motion/react'
import { api } from '@/api'
import CountUp from '@/components/react-bits/CountUp/CountUp'
import DotGrid from '@/components/react-bits/DotGrid/DotGrid'
import SpotlightCard from '@/components/react-bits/SpotlightCard/SpotlightCard'
import { RoleBadge } from '@/components/shared/StatusBadge'
import { Skeleton } from '@/components/ui/skeleton'
import { formatDateTime } from '@/lib/utils'
import { cn } from '@/lib/utils'

export default function AdminDashboard() {
  const { data: stats, isLoading: statsLoading } = useQuery({
    queryKey: ['admin-dashboard-stats'],
    queryFn: () => api.admin.getDashboardStats(),
    refetchInterval: 30_000,
  })

  const { data: logsData, isLoading: logsLoading } = useQuery({
    queryKey: ['recent-logins'],
    queryFn: () => api.audit.getRecentLogins(),
    refetchInterval: 60_000,
  })

  const statCards = stats ? [
    { label: 'TOTAL USERS',         value: stats.total_users,          icon: Users,          color: 'text-accent-cyan',   glow: '#00D1FF' },
    { label: 'OPEN CASES',          value: stats.open_cases,           icon: FolderOpen,     color: 'text-accent-blue',   glow: '#2979FF' },
    { label: 'TOTAL EVIDENCE',      value: stats.total_evidence,       icon: Database,       color: 'text-accent-violet', glow: '#8B5CF6' },
    { label: 'PENDING TRANSFERS',   value: stats.pending_transfers,    icon: ArrowLeftRight, color: 'text-warning',       glow: '#F59E0B' },
    { label: 'SECURITY EVENTS 24H', value: stats.security_events_24h,  icon: AlertTriangle,  color: 'text-critical',      glow: '#EF4444' },
    { label: 'VERIFIED EVIDENCE',   value: stats.verified_evidence,    icon: CheckCircle,    color: 'text-verified',      glow: '#22C55E' },
  ] : []

  return (
    <div className="relative min-h-full overflow-hidden">
      {/* Background */}
      <DotGrid
        className="absolute inset-0 z-0 opacity-10"
        baseColor="#00D1FF"
        activeColor="#00D1FF"
        glow={0.4}
        dotSize={2}
        gap={28}
        mouseInteraction={false}
        fade={0.6}
      />

      <div className="relative z-10 p-6 space-y-6">
        {/* Header */}
        <div className="flex items-center justify-between">
          <div>
            <div className="flex items-center gap-2 mb-1">
              <Shield className="w-5 h-5 text-accent-cyan" />
              <h1 className="font-mono text-xl font-semibold text-text-primary tracking-widest">
                COMMAND CENTRE
              </h1>
            </div>
            <p className="text-text-muted text-xs font-mono">
              {new Date().toLocaleString('en-US', { weekday: 'long', year: 'numeric', month: 'long', day: 'numeric', hour: '2-digit', minute: '2-digit' })}
            </p>
          </div>

          {/* Chain status */}
          {stats && (
            <div className={cn(
              'flex items-center gap-2 px-3 py-1.5 rounded border font-mono text-xs',
              stats.audit_chain_valid
                ? 'bg-verified/10 border-verified/30 text-verified'
                : 'bg-critical/10 border-critical/30 text-critical',
            )}>
              <Link2 className="w-3 h-3" />
              {stats.audit_chain_valid ? 'CHAIN INTACT' : 'CHAIN BROKEN'}
            </div>
          )}
        </div>

        {/* Stats grid */}
        <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-6 gap-4">
          {statsLoading
            ? Array.from({ length: 6 }).map((_, i) => (
                <Skeleton key={i} className="h-28 rounded bg-bg-surface/50" />
              ))
            : statCards.map((card, i) => (
                <motion.div
                  key={card.label}
                  initial={{ opacity: 0, y: 12 }}
                  animate={{ opacity: 1, y: 0 }}
                  transition={{ delay: i * 0.05, duration: 0.3 }}
                >
                  <SpotlightCard
                    className="p-4 panel h-28 flex flex-col justify-between cursor-default"
                    spotlightColor={card.glow}
                    spotlightSize={120}
                    intensity={0.1}
                  >
                    <card.icon className={cn('w-4 h-4', card.color)} />
                    <div>
                      <div className={cn('font-mono text-2xl font-bold', card.color)}>
                        <CountUp to={card.value} duration={1.5} separator="," />
                      </div>
                      <p className="text-text-muted text-[10px] font-mono tracking-wider mt-0.5">
                        {card.label}
                      </p>
                    </div>
                  </SpotlightCard>
                </motion.div>
              ))
          }
        </div>

        {/* Recent login activity */}
        <div className="panel p-4 space-y-3">
          <h2 className="section-heading flex items-center gap-2">
            <span className="w-1.5 h-4 rounded bg-accent-cyan inline-block" />
            RECENT LOGIN ACTIVITY
          </h2>

          {logsLoading ? (
            <div className="space-y-2">
              {Array.from({ length: 5 }).map((_, i) => (
                <Skeleton key={i} className="h-9 rounded bg-bg-surface/50" />
              ))}
            </div>
          ) : logsData && logsData.length > 0 ? (
            <div className="overflow-x-auto">
              <table className="w-full text-xs font-mono">
                <thead>
                  <tr className="text-text-muted border-b border-border">
                    <th className="text-left pb-2 pr-4 font-normal tracking-wider">USER</th>
                    <th className="text-left pb-2 pr-4 font-normal tracking-wider">ROLE</th>
                    <th className="text-left pb-2 pr-4 font-normal tracking-wider">IP ADDRESS</th>
                    <th className="text-left pb-2 pr-4 font-normal tracking-wider">TIME</th>
                    <th className="text-left pb-2 font-normal tracking-wider">RESULT</th>
                  </tr>
                </thead>
                <tbody>
                  {logsData.slice(0, 8).map((log, i) => (
                    <motion.tr
                      key={log.event_id}
                      initial={{ opacity: 0, x: -8 }}
                      animate={{ opacity: 1, x: 0 }}
                      transition={{ delay: i * 0.03 }}
                      className="border-b border-border/40 hover:bg-bg-elevated/50 transition-colors"
                    >
                      <td className="py-2 pr-4 text-text-primary">{log.actor?.username ?? log.actor_id.slice(0, 8)}</td>
                      <td className="py-2 pr-4">{log.actor && <RoleBadge role={log.actor.role} />}</td>
                      <td className="py-2 pr-4 text-text-code">{log.source_ip}</td>
                      <td className="py-2 pr-4 text-text-muted">{formatDateTime(log.timestamp)}</td>
                      <td className="py-2">
                        <span className={cn(
                          'px-1.5 py-0.5 rounded text-[10px] font-mono tracking-wider',
                          log.result === 'success'
                            ? 'bg-verified/15 text-verified'
                            : 'bg-critical/15 text-critical',
                        )}>
                          {log.result.toUpperCase()}
                        </span>
                      </td>
                    </motion.tr>
                  ))}
                </tbody>
              </table>
            </div>
          ) : (
            <p className="text-text-muted text-xs font-mono text-center py-6">No login activity recorded</p>
          )}
        </div>
      </div>
    </div>
  )
}
