import { useQuery } from '@tanstack/react-query'
import { Heart, Database, HardDrive, Shield, Wifi } from 'lucide-react'
import { motion } from 'motion/react'
import { api } from '@/api'
import FaultyTerminal from '@/components/react-bits/FaultyTerminal/FaultyTerminal'
import { formatDateTime } from '@/lib/utils'
import { cn } from '@/lib/utils'
import type { ServiceStatus } from '@/api/types'

function ServiceCard({ name, status, responseMs, icon: Icon }: { name: string; status: ServiceStatus; responseMs?: number; icon: React.ComponentType<{ className?: string }> }) {
  return (
    <motion.div
      initial={{ opacity: 0, y: 8 }}
      animate={{ opacity: 1, y: 0 }}
      className={cn(
        'panel p-4 space-y-3',
        status === 'down'     ? 'border-critical/40 bg-critical/5' :
        status === 'degraded' ? 'border-warning/40 bg-warning/5' : '',
      )}
    >
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-2">
          <Icon className={cn('w-4 h-4',
            status === 'operational' ? 'text-verified' :
            status === 'degraded'    ? 'text-warning' : 'text-critical')} />
          <span className="font-mono text-xs text-text-primary font-medium">{name}</span>
        </div>
        <span className={cn(
          'font-mono text-[10px] px-1.5 py-0.5 rounded tracking-wider border',
          status === 'operational' ? 'bg-verified/15 text-verified border-verified/30' :
          status === 'degraded'    ? 'bg-warning/15 text-warning border-warning/30' :
                                     'bg-critical/15 text-critical border-critical/30',
        )}>
          {status.toUpperCase()}
        </span>
      </div>
      {responseMs != null && (
        <p className="font-mono text-xs text-text-muted">Response: {responseMs}ms</p>
      )}
      <div className={cn('h-1 rounded overflow-hidden bg-bg-primary')}>
        <div
          className={cn(
            'h-full rounded transition-all duration-500',
            status === 'operational' ? 'bg-verified' :
            status === 'degraded'    ? 'bg-warning' : 'bg-critical',
          )}
          style={{ width: status === 'operational' ? '100%' : status === 'degraded' ? '50%' : '10%' }}
        />
      </div>
    </motion.div>
  )
}

export default function SystemHealth() {
  const { data, isLoading, dataUpdatedAt } = useQuery({
    queryKey: ['system-health'],
    queryFn: () => api.system.getHealth(),
    refetchInterval: 10_000,
  })

  const isDegraded = data && (
    Object.values(data.services).some(s => s !== 'operational')
  )

  return (
    <div className="relative min-h-full overflow-hidden">
      {isDegraded && (
        <FaultyTerminal className="absolute inset-0 z-0 opacity-15" />
      )}

      <div className="relative z-10 p-6 space-y-5">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2">
            <Heart className="w-5 h-5 text-accent-cyan" />
            <h1 className="font-mono text-xl font-semibold text-text-primary tracking-widest">SYSTEM HEALTH</h1>
          </div>
          {dataUpdatedAt > 0 && (
            <p className="font-mono text-xs text-text-muted">
              Last checked: {formatDateTime(new Date(dataUpdatedAt).toISOString())}
            </p>
          )}
        </div>

        {/* Overall status */}
        {data && (
          <div className={cn(
            'panel p-4 flex items-center gap-3',
            data.status === 'ok' ? 'border-verified/30 bg-verified/5' :
            data.status === 'degraded' ? 'border-warning/30 bg-warning/5' : 'border-critical/30 bg-critical/5',
          )}>
            <Wifi className={cn('w-5 h-5',
              data.status === 'ok' ? 'text-verified' :
              data.status === 'degraded' ? 'text-warning' : 'text-critical')} />
            <div>
              <p className={cn('font-mono text-sm font-semibold tracking-wider',
                data.status === 'ok' ? 'text-verified' :
                data.status === 'degraded' ? 'text-warning' : 'text-critical')}>
                SYSTEM {data.status.toUpperCase()}
              </p>
              {data.uptime_seconds != null && (
                <p className="font-mono text-xs text-text-muted">
                  Uptime: {Math.floor(data.uptime_seconds / 86400)}d {Math.floor((data.uptime_seconds % 86400) / 3600)}h
                </p>
              )}
            </div>
          </div>
        )}

        {/* Service grid */}
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
          {isLoading ? (
            Array.from({ length: 4 }).map((_, i) => (
              <div key={i} className="panel p-4 h-24 animate-pulse bg-bg-surface/50" />
            ))
          ) : data ? (
            <>
              <ServiceCard name="API Backend"       status={data.services.api}      icon={Wifi} />
              <ServiceCard name="Database"          status={data.services.database}  responseMs={data.response_times.database_ms} icon={Database} />
              <ServiceCard name="Evidence Storage"  status={data.services.storage}   responseMs={data.response_times.storage_ms}  icon={HardDrive} />
              <ServiceCard name="Audit Service"     status={data.services.audit}     icon={Shield} />
            </>
          ) : null}
        </div>
      </div>
    </div>
  )
}
