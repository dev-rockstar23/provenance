import { useState } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { ArrowLeft, Download, Zap, ArrowLeftRight, FileText } from 'lucide-react'
import { motion } from 'motion/react'
import { Button } from '@/components/ui/button'
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs'
import { Skeleton } from '@/components/ui/skeleton'
import { Textarea } from '@/components/ui/textarea'
import { api } from '@/api'
import HashDisplay from '@/components/shared/HashDisplay'
import { IntegrityBadge, LifecycleBadge } from '@/components/shared/StatusBadge'
import ScrollStack from '@/components/react-bits/ScrollStack/ScrollStack'
import { formatDate, formatDateTime, formatBytes } from '@/lib/utils'
import { cn } from '@/lib/utils'
import { useIsRole } from '@/stores/authStore'
import { toast } from 'sonner'

export default function EvidenceDetail() {
  const { id } = useParams<{ id: string }>()
  const navigate = useNavigate()
  const queryClient = useQueryClient()
  const isOfficer = useIsRole('officer')
  const isAnalyst = useIsRole('analyst')

  const [examNotes, setExamNotes] = useState('')
  const [savingNotes, setSavingNotes] = useState(false)

  const { data: evidence, isLoading } = useQuery({
    queryKey: ['evidence', id],
    queryFn: () => api.evidence.getById(id!),
    enabled: !!id,
  })

  const { data: custody } = useQuery({
    queryKey: ['custody', id],
    queryFn: () => api.custody.getChain(id!),
    enabled: !!id,
  })

  const { data: verifications } = useQuery({
    queryKey: ['evidence-verifications', id],
    queryFn: () => api.evidence.getVerifications(id!),
    enabled: !!id,
  })

  async function saveExamination() {
    if (!examNotes.trim() || !id) return
    setSavingNotes(true)
    try {
      await api.evidence.saveExamination(id, { notes: examNotes })
      toast.success('Examination notes saved')
      queryClient.invalidateQueries({ queryKey: ['evidence', id] })
      setExamNotes('')
    } catch {
      toast.error('Failed to save examination notes')
    } finally {
      setSavingNotes(false)
    }
  }

  async function downloadEvidence() {
    if (!id || !evidence) return
    try {
      const file = await api.evidence.download(id)
      const link = document.createElement('a')
      if (typeof file === 'string') {
        link.href = file
        link.target = '_blank'
        link.rel = 'noopener'
      } else {
        link.href = URL.createObjectURL(file)
        link.download = evidence.original_filename
      }
      document.body.appendChild(link)
      link.click()
      link.remove()
      if (typeof file !== 'string') {
        window.setTimeout(() => URL.revokeObjectURL(link.href), 1000)
      }
    } catch (error) {
      toast.error(`Evidence download failed: ${error instanceof Error ? error.message : 'Unknown error'}`)
    }
  }

  if (isLoading) {
    return (
      <div className="p-6 space-y-4">
        <Skeleton className="h-8 w-80 bg-bg-surface/50" />
        <Skeleton className="h-48 bg-bg-surface/50" />
      </div>
    )
  }

  if (!evidence) {
    return <div className="p-6 text-center"><p className="text-text-muted font-mono">Evidence not found</p></div>
  }

  const canTransfer = isOfficer && evidence.lifecycle_status === 'active'
  const canVerify   = (isAnalyst || isOfficer) && evidence.lifecycle_status === 'active'

  return (
    <div className="p-6 space-y-5">
      {/* Back + header */}
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-3">
          <button
            onClick={() => navigate('/evidence')}
            className="flex items-center gap-1.5 text-text-muted hover:text-accent-cyan transition-colors font-mono text-xs"
          >
            <ArrowLeft className="w-3.5 h-3.5" />
            Evidence Registry
          </button>
        </div>
        <div className="flex items-center gap-2">
          {canVerify && (
            <Button
              variant="outline"
              size="sm"
              onClick={() => navigate(`/evidence/${id}/verify`)}
              className="border-accent-cyan/30 text-accent-cyan hover:bg-accent-cyan/10 font-mono text-xs"
            >
              <Zap className="w-3.5 h-3.5 mr-1.5" />
              Verify Integrity
            </Button>
          )}
          {canTransfer && (
            <Button
              variant="outline"
              size="sm"
              onClick={() => navigate(`/evidence/${id}/custody`)}
              className="border-accent-blue/30 text-accent-blue hover:bg-accent-blue/10 font-mono text-xs"
            >
              <ArrowLeftRight className="w-3.5 h-3.5 mr-1.5" />
              Transfer
            </Button>
          )}
          <Button
            variant="outline"
            size="sm"
            onClick={downloadEvidence}
            className="border-border text-text-muted hover:border-accent-cyan/30 font-mono text-xs"
          >
            <Download className="w-3.5 h-3.5 mr-1.5" />
            Download
          </Button>
        </div>
      </div>

      {/* Evidence header */}
      <div className="panel p-5">
        <div className="flex items-start justify-between gap-4">
          <div className="space-y-1 flex-1 min-w-0">
            <h1 className="font-mono text-lg font-semibold text-text-primary truncate">
              {evidence.original_filename}
            </h1>
            <p className="font-mono text-xs text-text-code">{evidence.evidence_uid}</p>
          </div>
          <div className="flex flex-wrap gap-2 flex-shrink-0">
            <IntegrityBadge status={evidence.integrity_status} />
            <LifecycleBadge status={evidence.lifecycle_status} />
          </div>
        </div>

        <div className="mt-4 grid grid-cols-2 md:grid-cols-4 gap-4 text-xs font-mono">
          <div>
            <p className="text-text-muted tracking-wider text-[10px] mb-0.5">FILE SIZE</p>
            <p className="text-text-primary">{formatBytes(evidence.file_size)}</p>
          </div>
          <div>
            <p className="text-text-muted tracking-wider text-[10px] mb-0.5">MIME TYPE</p>
            <p className="text-text-primary">{evidence.mime_type}</p>
          </div>
          <div>
            <p className="text-text-muted tracking-wider text-[10px] mb-0.5">COLLECTED</p>
            <p className="text-text-primary">{formatDate(evidence.collection_date)}</p>
          </div>
          <div>
            <p className="text-text-muted tracking-wider text-[10px] mb-0.5">LOCATION</p>
            <p className="text-text-primary truncate">{evidence.collection_location ?? '—'}</p>
          </div>
          <div>
            <p className="text-text-muted tracking-wider text-[10px] mb-0.5">REGISTERED BY</p>
            <p className="text-text-primary">{evidence.registered_by_user?.username ?? evidence.registered_by.slice(0, 8)}</p>
          </div>
          <div>
            <p className="text-text-muted tracking-wider text-[10px] mb-0.5">REGISTERED AT</p>
            <p className="text-text-primary">{formatDateTime(evidence.registered_at)}</p>
          </div>
          <div>
            <p className="text-text-muted tracking-wider text-[10px] mb-0.5">CURRENT CUSTODIAN</p>
            <p className="text-text-primary">{evidence.current_custodian_user?.username ?? evidence.current_custodian.slice(0, 8)}</p>
          </div>
          <div>
            <p className="text-text-muted tracking-wider text-[10px] mb-0.5">CASE</p>
            <p className="text-text-primary">{evidence.case?.case_reference ?? evidence.case_id.slice(0, 8)}</p>
          </div>
        </div>

        {/* SHA-256 hash */}
        <div className="mt-4">
          <HashDisplay
            hash={evidence.sha256_hash}
            status={evidence.integrity_status}
            label="SHA-256 BASELINE FINGERPRINT — IMMUTABLE AFTER REGISTRATION"
          />
        </div>
      </div>

      {/* Tabs */}
      <Tabs defaultValue="custody" className="panel">
        <TabsList className="bg-bg-secondary border-b border-border rounded-none w-full justify-start h-10 p-0 gap-0">
          {[
            { value: 'custody',       label: 'Chain of Custody', icon: ArrowLeftRight },
            { value: 'verification',  label: 'Verification History', icon: Zap },
            { value: 'examination',   label: 'Examination Notes', icon: FileText },
          ].map(tab => (
            <TabsTrigger
              key={tab.value}
              value={tab.value}
              className="rounded-none h-10 px-4 font-mono text-xs tracking-wider data-[state=active]:border-b-2 data-[state=active]:border-accent-cyan data-[state=active]:text-accent-cyan text-text-muted hover:text-text-primary transition-colors"
            >
              <tab.icon className="w-3 h-3 mr-1.5" />
              {tab.label}
            </TabsTrigger>
          ))}
        </TabsList>

        {/* Custody timeline */}
        <TabsContent value="custody" className="p-4">
          {!custody?.length ? (
            <p className="text-text-muted font-mono text-xs text-center py-6">No custody events recorded</p>
          ) : (
            <div className="space-y-3">
              {custody.map((event, i) => (
                <motion.div
                  key={event.id}
                  initial={{ opacity: 0, x: -8 }}
                  animate={{ opacity: 1, x: 0 }}
                  transition={{ delay: i * 0.05 }}
                  className={cn(
                    'p-3 rounded border font-mono text-xs space-y-1.5',
                    event.status === 'accepted' ? 'bg-verified/5 border-verified/20' :
                    event.status === 'rejected' ? 'bg-critical/5 border-critical/20' :
                    'bg-warning/5 border-warning/20',
                  )}
                >
                  <div className="flex items-center justify-between">
                    <span className={cn(
                      'text-[10px] tracking-wider',
                      event.status === 'accepted' ? 'text-verified' :
                      event.status === 'rejected' ? 'text-critical' : 'text-warning',
                    )}>
                      {event.status.toUpperCase()}
                    </span>
                    <span className="text-text-muted text-[10px]">{formatDateTime(event.initiated_at)}</span>
                  </div>
                  <p className="text-text-primary">
                    {event.from_custodian_user?.username ?? '?'} → {event.to_custodian_user?.username ?? '?'}
                  </p>
                  <p className="text-text-muted">{event.transfer_reason}</p>
                </motion.div>
              ))}
            </div>
          )}
        </TabsContent>

        {/* Verification history */}
        <TabsContent value="verification" className="p-4">
          {!verifications?.length ? (
            <div className="text-center py-6">
              <Zap className="w-8 h-8 text-text-muted/20 mx-auto mb-2" />
              <p className="text-text-muted font-mono text-xs">No integrity checks performed yet</p>
              {canVerify && (
                <Button
                  variant="outline"
                  size="sm"
                  onClick={() => navigate(`/evidence/${id}/verify`)}
                  className="mt-3 border-accent-cyan/30 text-accent-cyan hover:bg-accent-cyan/10 font-mono text-xs"
                >
                  Run First Verification
                </Button>
              )}
            </div>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-xs font-mono">
                <thead>
                  <tr className="text-text-muted border-b border-border">
                    <th className="text-left pb-2 pr-4 font-normal">TIMESTAMP</th>
                    <th className="text-left pb-2 pr-4 font-normal">COMPUTED HASH</th>
                    <th className="text-left pb-2 pr-4 font-normal">RESULT</th>
                    <th className="text-left pb-2 font-normal">PERFORMED BY</th>
                  </tr>
                </thead>
                <tbody>
                  {verifications.map(check => (
                    <tr key={check.id} className="border-b border-border/40">
                      <td className="py-2 pr-4 text-text-muted">{formatDateTime(check.performed_at)}</td>
                      <td className="py-2 pr-4 text-text-code" title={check.calculated_hash}>{check.calculated_hash.slice(0, 16)}...</td>
                      <td className="py-2 pr-4">
                        <span className={cn(
                          'px-1.5 py-0.5 rounded text-[10px] tracking-wider',
                          check.result === 'pass' ? 'bg-verified/15 text-verified' : 'bg-critical/15 text-critical',
                        )}>
                          {check.result.toUpperCase()}
                        </span>
                      </td>
                      <td className="py-2 text-text-muted">{check.performed_by_user?.username ?? check.performed_by.slice(0, 8)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </TabsContent>

        {/* Examination notes */}
        <TabsContent value="examination" className="p-4 space-y-4">
          {isAnalyst && (
            <div className="space-y-2">
              <Textarea
                placeholder="Enter examination findings, methodology, tools used, observations..."
                value={examNotes}
                onChange={e => setExamNotes(e.target.value)}
                className="font-mono text-xs bg-bg-primary border-border text-text-primary placeholder:text-text-muted/50 focus:border-accent-cyan min-h-28 resize-none"
              />
              <Button
                onClick={saveExamination}
                disabled={!examNotes.trim() || savingNotes}
                className="btn-cyber font-mono text-xs tracking-wider"
              >
                {savingNotes ? 'Saving...' : 'Save Examination Notes'}
              </Button>
            </div>
          )}
          <p className="text-text-muted font-mono text-xs text-center py-4">
            {isAnalyst ? 'Historical notes will appear here' : 'Examination notes recorded by analysts appear here'}
          </p>
        </TabsContent>
      </Tabs>
    </div>
  )
}
