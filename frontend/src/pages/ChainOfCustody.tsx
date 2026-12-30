import { useParams, useNavigate } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import { ArrowLeft, Link2 } from 'lucide-react'
import { motion } from 'motion/react'
import { api } from '@/api'
import { Skeleton } from '@/components/ui/skeleton'
import WebThreads from '@/components/react-bits/WebThreads/WebThreads'
import AnimatedContent from '@/components/react-bits/AnimatedContent/AnimatedContent'
import { CustodyBadge, RoleBadge } from '@/components/shared/StatusBadge'
import { formatDateTime } from '@/lib/utils'
import { cn } from '@/lib/utils'

export default function ChainOfCustody() {
  const { id } = useParams<{ id: string }>()
  const navigate = useNavigate()

  const { data: evidence } = useQuery({
    queryKey: ['evidence', id],
    queryFn: () => api.evidence.getById(id!),
    enabled: !!id,
  })

  const { data: custody, isLoading } = useQuery({
    queryKey: ['custody', id],
    queryFn: () => api.custody.getChain(id!),
    enabled: !!id,
  })

  return (
    <div className="relative min-h-full overflow-hidden">
      {/* Background */}
      <WebThreads className="absolute inset-0 z-0 opacity-10" />

      <div className="relative z-10 p-6 space-y-5">
        {/* Back */}
        <button
          onClick={() => navigate(`/evidence/${id}`)}
          className="flex items-center gap-1.5 text-text-muted hover:text-accent-cyan transition-colors font-mono text-xs"
        >
          <ArrowLeft className="w-3.5 h-3.5" />
          Back to Evidence
        </button>

        {/* Header */}
        <div className="flex items-center gap-3">
          <Link2 className="w-5 h-5 text-accent-cyan" />
          <div>
            <h1 className="font-mono text-xl font-semibold text-text-primary tracking-widest">
              CHAIN OF CUSTODY
            </h1>
            {evidence && (
              <p className="font-mono text-xs text-text-muted">{evidence.original_filename}</p>
            )}
          </div>
        </div>

        {/* Timeline */}
        {isLoading ? (
          <div className="space-y-3">
            {[0,1,2].map(i => <Skeleton key={i} className="h-24 bg-bg-surface/50 rounded" />)}
          </div>
        ) : !custody?.length ? (
          <div className="text-center py-12">
            <Link2 className="w-12 h-12 text-text-muted/20 mx-auto mb-3" />
            <p className="font-mono text-text-muted text-xs">No custody events on record</p>
          </div>
        ) : (
          <div className="relative max-w-2xl">
            {/* Vertical line */}
            <div className="absolute left-5 top-0 bottom-0 w-px bg-border" />

            <div className="space-y-4">
              {custody.map((event, i) => (
                <AnimatedContent
                  key={event.id}
                  distance={20}
                  direction="vertical"
                  delay={i * 0.1}
                  threshold={0.1}
                >
                  <div className="flex gap-4 pl-12 relative">
                    {/* Timeline dot */}
                    <div className={cn(
                      'absolute left-3.5 top-4 w-3 h-3 rounded-full border-2 border-bg-primary',
                      event.status === 'accepted' ? 'bg-verified' :
                      event.status === 'rejected' ? 'bg-critical' : 'bg-warning',
                    )} />

                    <div className={cn(
                      'flex-1 panel p-4 space-y-2',
                      event.status === 'accepted' ? 'border-verified/20' :
                      event.status === 'rejected' ? 'border-critical/20' : 'border-warning/20',
                    )}>
                      <div className="flex items-start justify-between gap-2">
                        <div className="flex items-center gap-2">
                          <CustodyBadge status={event.status} />
                        </div>
                        <span className="font-mono text-[10px] text-text-muted whitespace-nowrap">
                          {formatDateTime(event.initiated_at)}
                        </span>
                      </div>

                      <div className="flex items-center gap-2 font-mono text-xs">
                        <div className="flex items-center gap-1">
                          {event.from_custodian_user && (
                            <RoleBadge role={event.from_custodian_user.role} />
                          )}
                          <span className="text-text-primary">
                            {event.from_custodian_user?.username ?? event.from_custodian.slice(0, 8)}
                          </span>
                        </div>
                        <span className="text-text-muted">→</span>
                        <div className="flex items-center gap-1">
                          {event.to_custodian_user && (
                            <RoleBadge role={event.to_custodian_user.role} />
                          )}
                          <span className="text-text-primary">
                            {event.to_custodian_user?.username ?? event.to_custodian.slice(0, 8)}
                          </span>
                        </div>
                      </div>

                      <p className="font-mono text-xs text-text-muted">{event.transfer_reason}</p>

                      {event.transfer_notes && (
                        <p className="font-mono text-xs text-text-muted/60 italic">
                          Note: {event.transfer_notes}
                        </p>
                      )}

                      {event.accepted_at && (
                        <p className="font-mono text-[10px] text-text-muted">
                          {event.status === 'accepted' ? 'Accepted' : 'Rejected'}: {formatDateTime(event.accepted_at)}
                        </p>
                      )}
                    </div>
                  </div>
                </AnimatedContent>
              ))}
            </div>
          </div>
        )}
      </div>
    </div>
  )
}
