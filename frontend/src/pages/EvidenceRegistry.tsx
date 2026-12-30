import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { useNavigate } from 'react-router-dom'
import { Search, Filter, Database, Copy, Check, ChevronRight } from 'lucide-react'
import { motion } from 'motion/react'
import { api } from '@/api'
import { Input } from '@/components/ui/input'
import { Button } from '@/components/ui/button'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { Skeleton } from '@/components/ui/skeleton'
import { IntegrityBadge, LifecycleBadge } from '@/components/shared/StatusBadge'
import GridMotion from '@/components/react-bits/GridMotion/GridMotion'
import { formatBytes, formatDate, truncateHash, copyToClipboard } from '@/lib/utils'
import { cn } from '@/lib/utils'
import type { IntegrityStatus, LifecycleStatus } from '@/api/types'

export default function EvidenceRegistry() {
  const navigate = useNavigate()
  const [search, setSearch]           = useState('')
  const [integrityFilter, setIntFil]  = useState<IntegrityStatus | 'all'>('all')
  const [lifecycleFilter, setLifeFil] = useState<LifecycleStatus | 'all'>('all')
  const [page, setPage]               = useState(1)
  const [copiedId, setCopiedId]       = useState<string | null>(null)

  const { data, isLoading, isError } = useQuery({
    queryKey: ['evidence', { search, integrityFilter, lifecycleFilter, page }],
    queryFn: () => api.evidence.list({
      page,
      page_size: 10,
      search: search || undefined,
      integrity_status: integrityFilter !== 'all' ? integrityFilter : undefined,
      lifecycle_status: lifecycleFilter !== 'all' ? lifecycleFilter : undefined,
    }),
    placeholderData: prev => prev,
  })

  async function handleCopyHash(hash: string) {
    await copyToClipboard(hash)
    setCopiedId(hash)
    setTimeout(() => setCopiedId(null), 1500)
  }

  return (
    <div className="relative min-h-full overflow-hidden">
      <GridMotion
        className="absolute inset-0 z-0 opacity-[0.06]"
        items={[]}
        tileColor="#0B1020"
        dim={0.3}
        theme="dark"
      />

      <div className="relative z-10 p-6 space-y-4">
        {/* Header */}
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2">
            <Database className="w-5 h-5 text-accent-cyan" />
            <h1 className="font-mono text-xl font-semibold text-text-primary tracking-widest">
              EVIDENCE REGISTRY
            </h1>
            {data && (
              <span className="px-2 py-0.5 rounded bg-accent-cyan/15 text-accent-cyan text-xs font-mono border border-accent-cyan/30">
                {data.total} items
              </span>
            )}
          </div>
        </div>

        {/* Filters */}
        <div className="flex flex-wrap gap-3">
          <div className="relative flex-1 min-w-48">
            <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-3.5 h-3.5 text-text-muted" />
            <Input
              placeholder="Search filename, hash, UID..."
              value={search}
              onChange={e => { setSearch(e.target.value); setPage(1) }}
              className="pl-9 font-mono text-xs bg-bg-primary border-border text-text-primary placeholder:text-text-muted/50 focus:border-accent-cyan"
            />
          </div>
          <Select value={integrityFilter} onValueChange={v => { setIntFil(v as IntegrityStatus | 'all'); setPage(1) }}>
            <SelectTrigger className="w-36 font-mono text-xs bg-bg-primary border-border text-text-primary focus:ring-accent-cyan/20">
              <Filter className="w-3 h-3 mr-1" />
              <SelectValue placeholder="Integrity" />
            </SelectTrigger>
            <SelectContent className="bg-bg-elevated border-border font-mono text-xs">
              <SelectItem value="all">All Integrity</SelectItem>
              <SelectItem value="verified">Verified</SelectItem>
              <SelectItem value="compromised">Compromised</SelectItem>
              <SelectItem value="unchecked">Unchecked</SelectItem>
            </SelectContent>
          </Select>
          <Select value={lifecycleFilter} onValueChange={v => { setLifeFil(v as LifecycleStatus | 'all'); setPage(1) }}>
            <SelectTrigger className="w-36 font-mono text-xs bg-bg-primary border-border text-text-primary focus:ring-accent-cyan/20">
              <SelectValue placeholder="Status" />
            </SelectTrigger>
            <SelectContent className="bg-bg-elevated border-border font-mono text-xs">
              <SelectItem value="all">All Status</SelectItem>
              <SelectItem value="active">Active</SelectItem>
              <SelectItem value="in_transfer">In Transfer</SelectItem>
              <SelectItem value="retired">Retired</SelectItem>
            </SelectContent>
          </Select>
        </div>

        {/* Table */}
        <div className="panel overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full">
              <thead>
                <tr className="border-b border-border bg-bg-secondary">
                  {['EVIDENCE UID','FILENAME','CASE','SHA-256','SIZE','COLLECTED','INTEGRITY','STATUS'].map(h => (
                    <th key={h} className="text-left px-4 py-3 font-mono text-[10px] text-text-muted tracking-widest font-normal whitespace-nowrap">
                      {h}
                    </th>
                  ))}
                  <th className="px-4 py-3" />
                </tr>
              </thead>
              <tbody>
                {isLoading
                  ? Array.from({ length: 5 }).map((_, i) => (
                      <tr key={i} className="border-b border-border/40">
                        {Array.from({ length: 9 }).map((_, j) => (
                          <td key={j} className="px-4 py-3">
                            <Skeleton className="h-4 w-full bg-bg-surface/50" />
                          </td>
                        ))}
                      </tr>
                    ))
                  : isError
                  ? (
                    <tr>
                      <td colSpan={9} className="text-center py-12 text-text-muted font-mono text-xs">
                        Failed to load evidence. Check your connection.
                      </td>
                    </tr>
                  )
                  : !data?.items.length
                  ? (
                    <tr>
                      <td colSpan={9} className="text-center py-12">
                        <Database className="w-8 h-8 text-text-muted/30 mx-auto mb-2" />
                        <p className="text-text-muted font-mono text-xs">No evidence items found</p>
                      </td>
                    </tr>
                  )
                  : data.items.map((ev, i) => (
                      <motion.tr
                        key={ev.id}
                        initial={{ opacity: 0 }}
                        animate={{ opacity: 1 }}
                        transition={{ delay: i * 0.03 }}
                        className="border-b border-border/40 hover:bg-bg-elevated/50 transition-colors cursor-pointer"
                        onClick={() => navigate(`/evidence/${ev.id}`)}
                      >
                        <td className="px-4 py-3 font-mono text-xs text-text-code" title={ev.evidence_uid}>
                          {ev.evidence_uid.slice(0, 8)}...
                        </td>
                        <td className="px-4 py-3 font-mono text-xs text-text-primary max-w-32 truncate">
                          {ev.original_filename}
                        </td>
                        <td className="px-4 py-3 font-mono text-xs text-text-muted">
                          {ev.case?.case_reference ?? ev.case_id.slice(0, 8)}
                        </td>
                        <td className="px-4 py-3">
                          <div className="flex items-center gap-1">
                            <span
                              className={cn(
                                'font-mono text-[10px] tracking-wider',
                                ev.integrity_status === 'compromised' ? 'text-critical' : 'text-text-code',
                              )}
                              title={ev.sha256_hash}
                            >
                              {truncateHash(ev.sha256_hash, 12)}
                            </span>
                            <button
                              onClick={e => { e.stopPropagation(); handleCopyHash(ev.sha256_hash) }}
                              className="text-text-muted/50 hover:text-accent-cyan transition-colors"
                              aria-label="Copy SHA-256 hash"
                            >
                              {copiedId === ev.sha256_hash
                                ? <Check className="w-3 h-3 text-verified" />
                                : <Copy className="w-3 h-3" />
                              }
                            </button>
                          </div>
                        </td>
                        <td className="px-4 py-3 font-mono text-xs text-text-muted whitespace-nowrap">
                          {formatBytes(ev.file_size)}
                        </td>
                        <td className="px-4 py-3 font-mono text-xs text-text-muted whitespace-nowrap">
                          {formatDate(ev.collection_date)}
                        </td>
                        <td className="px-4 py-3">
                          <IntegrityBadge status={ev.integrity_status} />
                        </td>
                        <td className="px-4 py-3">
                          <LifecycleBadge status={ev.lifecycle_status} />
                        </td>
                        <td className="px-4 py-3">
                          <ChevronRight className="w-4 h-4 text-text-muted/50" />
                        </td>
                      </motion.tr>
                    ))
                }
              </tbody>
            </table>
          </div>

          {/* Pagination */}
          {data && data.total_pages > 1 && (
            <div className="flex items-center justify-between px-4 py-3 border-t border-border">
              <span className="font-mono text-xs text-text-muted">
                Page {data.page} of {data.total_pages} · {data.total} total
              </span>
              <div className="flex gap-2">
                <Button
                  variant="outline"
                  size="sm"
                  onClick={() => setPage(p => Math.max(1, p - 1))}
                  disabled={page === 1}
                  className="border-border text-text-muted hover:border-accent-cyan/40 font-mono text-xs"
                >
                  Previous
                </Button>
                <Button
                  variant="outline"
                  size="sm"
                  onClick={() => setPage(p => Math.min(data.total_pages, p + 1))}
                  disabled={page === data.total_pages}
                  className="border-border text-text-muted hover:border-accent-cyan/40 font-mono text-xs"
                >
                  Next
                </Button>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  )
}
