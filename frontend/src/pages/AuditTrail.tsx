import { useState } from 'react'
import { useQuery, useMutation } from '@tanstack/react-query'
import { Link2, ChevronDown, ChevronRight, ShieldCheck, ShieldAlert } from 'lucide-react'
import { motion, AnimatePresence } from 'motion/react'
import { Button } from '@/components/ui/button'
import { Skeleton } from '@/components/ui/skeleton'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { api } from '@/api'
import { RoleBadge } from '@/components/shared/StatusBadge'
import { formatDateTime } from '@/lib/utils'
import { cn } from '@/lib/utils'
import type { AuditLog } from '@/api/types'

const EVENT_TYPES = [
  'AUTH_LOGIN_SUCCESS','AUTH_LOGIN_FAILURE','USER_CREATED','EVIDENCE_REGISTERED',
  'CUSTODY_TRANSFER_INITIATED','CUSTODY_TRANSFER_ACCEPTED','CUSTODY_TRANSFER_REJECTED',
  'INTEGRITY_CHECK_PASSED','INTEGRITY_CHECK_FAILED','KEY_CREATED','SYSTEM_INIT',
]

function ExpandedRow({ log }: { log: AuditLog }) {
  return (
    <motion.div
      initial={{ opacity: 0, height: 0 }}
      animate={{ opacity: 1, height: 'auto' }}
      exit={{ opacity: 0, height: 0 }}
      className="bg-bg-primary border-b border-border"
    >
      <div className="px-4 py-3 grid grid-cols-1 md:grid-cols-3 gap-4 font-mono text-xs">
        <div className="space-y-2">
          <div>
            <p className="text-[10px] text-text-muted tracking-wider">PREVIOUS HASH</p>
            <p className="text-text-code break-all mt-0.5">{log.previous_hash}</p>
          </div>
          <div>
            <p className="text-[10px] text-text-muted tracking-wider">CURRENT HASH</p>
            <p className="text-text-code break-all mt-0.5">{log.current_hash}</p>
          </div>
        </div>
        <div>
          <p className="text-[10px] text-text-muted tracking-wider">ED25519 SIGNATURE</p>
          <p className="text-text-code break-all mt-0.5">{log.ed25519_signature}</p>
        </div>
        <div>
          <p className="text-[10px] text-text-muted tracking-wider">METADATA</p>
          <pre className="text-text-muted text-[10px] mt-0.5 overflow-auto max-h-20">
            {JSON.stringify(log.metadata_json, null, 2)}
          </pre>
        </div>
      </div>
    </motion.div>
  )
}

export default function AuditTrail() {
  const [expanded, setExpanded] = useState<string | null>(null)
  const [eventTypeFilter, setEventTypeFilter] = useState<string>('all')
  const [page, setPage] = useState(1)
  const [chainStatus, setChainStatus] = useState<{ valid: boolean; count: number } | null>(null)

  const { data, isLoading } = useQuery({
    queryKey: ['audit-logs', { eventTypeFilter, page }],
    queryFn: () => api.audit.listLogs({
      page,
      page_size: 20,
      event_type: eventTypeFilter !== 'all' ? eventTypeFilter : undefined,
    }),
  })

  const verifyMutation = useMutation({
    mutationFn: () => api.audit.verifyChain(),
    onSuccess: (res) => setChainStatus({ valid: res.valid, count: res.entries_verified }),
  })

  return (
    <div className="p-6 space-y-4">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-2">
          <Link2 className="w-5 h-5 text-accent-cyan" />
          <h1 className="font-mono text-xl font-semibold text-text-primary tracking-widest">AUDIT TRAIL</h1>
        </div>
        <Button
          onClick={() => verifyMutation.mutate()}
          disabled={verifyMutation.isPending}
          className="btn-cyber font-mono text-xs tracking-wider"
        >
          {verifyMutation.isPending ? 'VERIFYING...' : 'VERIFY CHAIN →'}
        </Button>
      </div>

      {/* Chain status banner */}
      {chainStatus && (
        <motion.div
          initial={{ opacity: 0, y: -4 }}
          animate={{ opacity: 1, y: 0 }}
          className={cn(
            'flex items-center gap-3 px-4 py-3 rounded border font-mono text-sm',
            chainStatus.valid
              ? 'bg-verified/10 border-verified/30 text-verified'
              : 'bg-critical/10 border-critical/30 text-critical',
          )}
        >
          {chainStatus.valid
            ? <ShieldCheck className="w-5 h-5" />
            : <ShieldAlert className="w-5 h-5" />
          }
          <span>
            {chainStatus.valid
              ? `AUDIT CHAIN INTEGRITY VERIFIED — ${chainStatus.count} entries checked`
              : `CHAIN INTEGRITY COMPROMISED — tampering detected`
            }
          </span>
        </motion.div>
      )}

      {/* Filters */}
      <div className="flex gap-3">
        <Select value={eventTypeFilter} onValueChange={v => { setEventTypeFilter(v); setPage(1) }}>
          <SelectTrigger className="w-56 font-mono text-xs bg-bg-primary border-border text-text-primary">
            <SelectValue placeholder="All event types" />
          </SelectTrigger>
          <SelectContent className="bg-bg-elevated border-border font-mono text-xs">
            <SelectItem value="all">All event types</SelectItem>
            {EVENT_TYPES.map(et => <SelectItem key={et} value={et}>{et}</SelectItem>)}
          </SelectContent>
        </Select>
      </div>

      {/* Log table */}
      <div className="panel overflow-hidden">
        <table className="w-full">
          <thead>
            <tr className="border-b border-border bg-bg-secondary">
              {['TIMESTAMP','EVENT TYPE','ACTOR','ROLE','IP ADDRESS','RESULT'].map(h => (
                <th key={h} className="text-left px-4 py-3 font-mono text-[10px] text-text-muted tracking-widest font-normal">{h}</th>
              ))}
              <th className="px-4 py-3" />
            </tr>
          </thead>
          <tbody>
            {isLoading
              ? Array.from({ length: 8 }).map((_, i) => (
                  <tr key={i} className="border-b border-border/40">
                    {Array.from({ length: 7 }).map((_, j) => (
                      <td key={j} className="px-4 py-3"><Skeleton className="h-4 bg-bg-surface/50" /></td>
                    ))}
                  </tr>
                ))
              : data?.items.map(log => (
                <>
                  <tr
                    key={log.event_id}
                    className="border-b border-border/40 hover:bg-bg-elevated/50 transition-colors cursor-pointer"
                    onClick={() => setExpanded(expanded === log.event_id ? null : log.event_id)}
                  >
                    <td className="px-4 py-3 font-mono text-[10px] text-text-muted whitespace-nowrap">{formatDateTime(log.timestamp)}</td>
                    <td className="px-4 py-3">
                      <span className={cn(
                        'font-mono text-[10px] px-1.5 py-0.5 rounded tracking-wider',
                        log.event_type.includes('FAIL') || log.event_type.includes('COMPROMISED')
                          ? 'bg-critical/15 text-critical'
                          : log.event_type.includes('SUCCESS') || log.event_type.includes('PASSED') || log.event_type.includes('ACCEPTED')
                          ? 'bg-verified/15 text-verified'
                          : 'bg-accent-cyan/10 text-accent-cyan',
                      )}>
                        {log.event_type}
                      </span>
                    </td>
                    <td className="px-4 py-3 font-mono text-xs text-text-primary">{log.actor?.username ?? log.actor_id.slice(0, 8)}</td>
                    <td className="px-4 py-3">{log.actor && <RoleBadge role={log.actor.role} />}</td>
                    <td className="px-4 py-3 font-mono text-[10px] text-text-code">{log.source_ip}</td>
                    <td className="px-4 py-3">
                      <span className={cn('font-mono text-[10px] px-1.5 py-0.5 rounded tracking-wider',
                        log.result === 'success' ? 'bg-verified/15 text-verified' : 'bg-critical/15 text-critical')}>
                        {log.result.toUpperCase()}
                      </span>
                    </td>
                    <td className="px-4 py-3">
                      {expanded === log.event_id
                        ? <ChevronDown className="w-3.5 h-3.5 text-text-muted" />
                        : <ChevronRight className="w-3.5 h-3.5 text-text-muted" />
                      }
                    </td>
                  </tr>
                  <AnimatePresence>
                    {expanded === log.event_id && (
                      <tr key={`${log.event_id}-expanded`}>
                        <td colSpan={7} className="p-0">
                          <ExpandedRow log={log} />
                        </td>
                      </tr>
                    )}
                  </AnimatePresence>
                </>
              ))
            }
          </tbody>
        </table>

        {/* Pagination */}
        {data && data.total_pages > 1 && (
          <div className="flex items-center justify-between px-4 py-3 border-t border-border">
            <span className="font-mono text-xs text-text-muted">Page {data.page} of {data.total_pages}</span>
            <div className="flex gap-2">
              <Button variant="outline" size="sm" onClick={() => setPage(p => Math.max(1, p - 1))} disabled={page === 1}
                className="border-border text-text-muted font-mono text-xs">Previous</Button>
              <Button variant="outline" size="sm" onClick={() => setPage(p => Math.min(data.total_pages, p + 1))} disabled={page === data.total_pages}
                className="border-border text-text-muted font-mono text-xs">Next</Button>
            </div>
          </div>
        )}
      </div>
    </div>
  )
}
