import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { Shield, AlertTriangle } from 'lucide-react'
import { motion } from 'motion/react'
import { api } from '@/api'
import { Skeleton } from '@/components/ui/skeleton'
import SplitFlapText from '@/components/react-bits/SplitFlapText/SplitFlapText'
import Topography from '@/components/react-bits/Topography/Topography'
import { SeverityBadge } from '@/components/shared/StatusBadge'
import { formatDateTime } from '@/lib/utils'
import { cn } from '@/lib/utils'
import type { Severity } from '@/api/types'

const SEVERITY_LEVELS: Severity[] = ['INFO', 'LOW', 'MEDIUM', 'HIGH', 'CRITICAL']

export default function SecurityMonitoring() {
  const [severityFilter, setSeverityFilter] = useState<Severity | 'all'>('all')

  const { data, isLoading } = useQuery({
    queryKey: ['security-events', severityFilter],
    queryFn: () => api.audit.listSecurityEvents({
      severity: severityFilter !== 'all' ? severityFilter : undefined,
    }),
    refetchInterval: 30_000,
  })

  const latestEvent = data?.items[0]

  return (
    <div className="relative min-h-full overflow-hidden">
      <Topography className="absolute inset-0 z-0 opacity-[0.07]" />

      <div className="relative z-10 p-6 space-y-5">
        <div className="flex items-center gap-2">
          <Shield className="w-5 h-5 text-accent-cyan" />
          <h1 className="font-mono text-xl font-semibold text-text-primary tracking-widest">SECURITY MONITORING</h1>
        </div>

        {/* Live event ticker */}
        {latestEvent && (
          <div className="panel p-3 flex items-center gap-3">
            <div className="w-1.5 h-6 rounded bg-warning flex-shrink-0 animate-pulse" />
            <div className="font-mono text-xs text-warning min-w-0">
              <SplitFlapText
                text={latestEvent.description.slice(0, 80)}
                className="text-warning"
              />
            </div>
          </div>
        )}

        {/* Severity filters */}
        <div className="flex gap-2 flex-wrap">
          <button
            onClick={() => setSeverityFilter('all')}
            className={cn('px-3 py-1.5 rounded font-mono text-xs border transition-colors',
              severityFilter === 'all'
                ? 'bg-accent-cyan/15 border-accent-cyan/30 text-accent-cyan'
                : 'border-border text-text-muted hover:border-accent-cyan/20')}
          >
            ALL {data?.total != null && <span className="ml-1 opacity-60">({data.total})</span>}
          </button>
          {SEVERITY_LEVELS.map(sev => {
            const count = data?.items.filter(e => e.severity === sev).length ?? 0
            return (
              <button
                key={sev}
                onClick={() => setSeverityFilter(sev)}
                className={cn('px-3 py-1.5 rounded font-mono text-xs border transition-colors',
                  severityFilter === sev
                    ? 'bg-accent-cyan/15 border-accent-cyan/30 text-accent-cyan'
                    : 'border-border text-text-muted hover:border-accent-cyan/20')}
              >
                {sev} {count > 0 && <span className="ml-1 opacity-60">({count})</span>}
              </button>
            )
          })}
        </div>

        {/* Event feed */}
        <div className="space-y-2">
          {isLoading
            ? Array.from({ length: 5 }).map((_, i) => <Skeleton key={i} className="h-20 bg-bg-surface/50" />)
            : !data?.items.length
            ? (
              <div className="text-center py-12">
                <Shield className="w-10 h-10 text-verified/30 mx-auto mb-2" />
                <p className="font-mono text-xs text-text-muted">No security events matching the current filter</p>
              </div>
            )
            : data.items.map((event, i) => (
                <motion.div
                  key={event.id}
                  initial={{ opacity: 0, x: -8 }}
                  animate={{ opacity: 1, x: 0 }}
                  transition={{ delay: i * 0.03 }}
                  className={cn(
                    'flex gap-4 p-4 panel',
                    event.severity === 'CRITICAL' ? 'border-critical/30 bg-critical/5' :
                    event.severity === 'HIGH'     ? 'border-critical/20' :
                    event.severity === 'MEDIUM'   ? 'border-warning/20' : '',
                  )}
                >
                  <div className={cn(
                    'w-1 self-stretch rounded flex-shrink-0',
                    event.severity === 'CRITICAL' ? 'bg-critical' :
                    event.severity === 'HIGH'     ? 'bg-critical/70' :
                    event.severity === 'MEDIUM'   ? 'bg-warning' :
                    event.severity === 'LOW'      ? 'bg-info' : 'bg-text-muted',
                  )} />
                  <div className="flex-1 min-w-0 space-y-1">
                    <div className="flex items-center gap-2 flex-wrap">
                      <SeverityBadge severity={event.severity} />
                      <span className="font-mono text-xs text-text-muted">{event.event_type}</span>
                    </div>
                    <p className="font-mono text-xs text-text-primary">{event.description}</p>
                    <div className="flex items-center gap-4 font-mono text-[10px] text-text-muted">
                      <span>IP: <span className="text-text-code">{event.source_ip}</span></span>
                      {event.actor_username && <span>User: {event.actor_username}</span>}
                      <span>{formatDateTime(event.timestamp)}</span>
                    </div>
                  </div>
                  <AlertTriangle className={cn('w-4 h-4 flex-shrink-0 mt-0.5',
                    event.severity === 'CRITICAL' ? 'text-critical animate-pulse' :
                    event.severity === 'HIGH'     ? 'text-critical/70' :
                    event.severity === 'MEDIUM'   ? 'text-warning' : 'text-text-muted/40')} />
                </motion.div>
              ))
          }
        </div>
      </div>
    </div>
  )
}
