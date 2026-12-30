import { useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useNavigate } from 'react-router-dom'
import { AlertTriangle, FolderOpen, PackagePlus, Plus, Send, ShieldCheck } from 'lucide-react'
import { motion } from 'motion/react'
import { toast } from 'sonner'
import { api } from '@/api'
import type { Case, Evidence, EvidenceFolder } from '@/api/types'
import { Button } from '@/components/ui/button'
import { Dialog, DialogContent, DialogFooter, DialogHeader, DialogTitle } from '@/components/ui/dialog'
import { Label } from '@/components/ui/label'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { Textarea } from '@/components/ui/textarea'
import { IntegrityBadge, LifecycleBadge } from '@/components/shared/StatusBadge'
import { formatBytes, formatDate } from '@/lib/utils'
import { useCurrentUser } from '@/stores/authStore'

interface FolderEntry {
  folder: EvidenceFolder
  case: Case
  evidence: Evidence[]
}

async function listAllEvidence(): Promise<Evidence[]> {
  const firstPage = await api.evidence.list({ page: 1, page_size: 100 })
  if (firstPage.total_pages <= 1) return firstPage.items

  const remainingPages = await Promise.all(
    Array.from({ length: firstPage.total_pages - 1 }, (_, index) =>
      api.evidence.list({ page: index + 2, page_size: 100 }),
    ),
  )
  return [...firstPage.items, ...remainingPages.flatMap(page => page.items)]
}

function errorMessage(error: unknown): string {
  return error instanceof Error ? error.message : 'Unknown error'
}

export default function EvidenceFolders() {
  const navigate = useNavigate()
  const user = useCurrentUser()
  const queryClient = useQueryClient()
  const [selectedFolder, setSelectedFolder] = useState<FolderEntry | null>(null)
  const [analystId, setAnalystId] = useState('')
  const [reason, setReason] = useState('Transfer evidence for forensic examination')
  const [notes, setNotes] = useState('')

  const casesQuery = useQuery({
    queryKey: ['cases'],
    queryFn: () => api.cases.list(),
  })
  const evidenceQuery = useQuery({
    queryKey: ['officer-folder-evidence'],
    queryFn: listAllEvidence,
  })
  const analystsQuery = useQuery({
    queryKey: ['custody-analysts'],
    queryFn: () => api.custody.listAnalysts(),
  })
  const foldersQuery = useQuery({
    queryKey: ['officer-evidence-folders', casesQuery.data?.items.map(c => c.id)],
    enabled: !!casesQuery.data,
    queryFn: async () => {
      const ownedCases = casesQuery.data!.items.filter(c => c.created_by === user.id)
      const foldersByCase = await Promise.all(
        ownedCases.map(async c => ({
          case: c,
          folders: await api.cases.getFolders(c.id),
        })),
      )
      return foldersByCase.flatMap(({ case: caseItem, folders }) =>
        folders.map(folder => ({ folder, case: caseItem })),
      )
    },
  })

  const folders: FolderEntry[] = (foldersQuery.data ?? []).map(entry => ({
    ...entry,
    evidence: (evidenceQuery.data ?? []).filter(item => item.folder_id === entry.folder.id),
  }))

  const sendMutation = useMutation({
    mutationFn: async ({ folder, analyst, transferReason, transferNotes }: {
      folder: FolderEntry
      analyst: string
      transferReason: string
      transferNotes: string
    }) => {
      const eligibleItems = folder.evidence.filter(item =>
        item.current_custodian === user.id && item.lifecycle_status === 'active',
      )
      let sent = 0
      const failures: string[] = []

      for (const item of eligibleItems) {
        try {
          await api.custody.initiateTransfer({
            evidence_id: item.id,
            to_custodian: analyst,
            transfer_reason: transferReason,
            transfer_notes: transferNotes || undefined,
          })
          sent += 1
        } catch (error) {
          failures.push(`${item.original_filename}: ${errorMessage(error)}`)
        }
      }

      return { sent, attempted: eligibleItems.length, failures }
    },
    onSuccess: ({ sent, attempted, failures }) => {
      queryClient.invalidateQueries({ queryKey: ['officer-folder-evidence'] })
      queryClient.invalidateQueries({ queryKey: ['evidence'] })
      queryClient.invalidateQueries({ queryKey: ['transfers-outgoing'] })
      queryClient.invalidateQueries({ queryKey: ['transfers-incoming'] })
      setSelectedFolder(null)
      setAnalystId('')
      setNotes('')
      if (failures.length) {
        toast.error(`Sent ${sent} of ${attempted} items. ${failures[0]}`)
      } else if (sent) {
        toast.success(`${sent} evidence item${sent === 1 ? '' : 's'} sent to the analyst for acceptance`)
      } else {
        toast.error('No eligible evidence items could be transferred')
      }
    },
  })

  const eligibleItems = selectedFolder?.evidence.filter(item =>
    item.current_custodian === user.id && item.lifecycle_status === 'active',
  ) ?? []

  function openTransfer(folder: FolderEntry) {
    setSelectedFolder(folder)
    setAnalystId(analystsQuery.data?.[0]?.id ?? '')
    setReason(`Transfer ${folder.folder.folder_name} for forensic examination`)
    setNotes('')
  }

  function handleTransfer() {
    if (!selectedFolder || !analystId || !reason.trim() || eligibleItems.length === 0) return
    sendMutation.mutate({
      folder: selectedFolder,
      analyst: analystId,
      transferReason: reason.trim(),
      transferNotes: notes.trim(),
    })
  }

  const isLoading = casesQuery.isLoading || evidenceQuery.isLoading || foldersQuery.isLoading || analystsQuery.isLoading
  const isError = casesQuery.isError || evidenceQuery.isError || foldersQuery.isError || analystsQuery.isError

  return (
    <div className="p-6 space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <div className="flex items-center gap-2">
            <FolderOpen className="w-5 h-5 text-accent-cyan" />
            <h1 className="font-mono text-xl font-semibold text-text-primary tracking-widest">EVIDENCE FOLDERS</h1>
          </div>
          <p className="font-mono text-xs text-text-muted mt-1">
            Organize case evidence and transfer eligible items to an analyst through the custody chain.
          </p>
        </div>
        <Button onClick={() => navigate('/evidence/register')} className="btn-cyber font-mono text-xs">
          <PackagePlus className="w-3.5 h-3.5 mr-1.5" />
          Create folder
        </Button>
      </div>

      <div className="panel p-4 flex items-start gap-3 border-accent-cyan/15">
        <ShieldCheck className="w-4 h-4 text-accent-cyan mt-0.5 flex-shrink-0" />
        <p className="font-mono text-xs text-text-muted">
          Folder transfers create an individual, auditable custody request for each eligible evidence file.
          The analyst must accept each item before custody changes.
        </p>
      </div>

      {!isLoading && !isError && analystsQuery.data?.length === 0 && (
        <div className="panel p-4 flex items-center gap-2 font-mono text-xs text-warning">
          <AlertTriangle className="w-4 h-4" />
          No active analysts are available to receive evidence transfers.
        </div>
      )}

      {isLoading ? (
        <div className="panel p-6 text-center font-mono text-xs text-text-muted">Loading folders and evidence…</div>
      ) : isError ? (
        <div className="panel p-6 flex items-center justify-center gap-2 font-mono text-xs text-critical">
          <AlertTriangle className="w-4 h-4" />
          Could not load folders, evidence, or active analysts. Check the server connection and try again.
        </div>
      ) : !folders.length ? (
        <div className="panel p-10 text-center space-y-3">
          <FolderOpen className="w-9 h-9 text-text-muted/30 mx-auto" />
          <p className="font-mono text-xs text-text-muted">No evidence folders found in your cases.</p>
          <Button onClick={() => navigate('/evidence/register')} variant="outline" className="font-mono text-xs">
            Register evidence and create a folder
          </Button>
        </div>
      ) : (
        <div className="grid grid-cols-1 xl:grid-cols-2 gap-4">
          {folders.map((entry, index) => {
            const eligibleCount = entry.evidence.filter(item =>
              item.current_custodian === user.id && item.lifecycle_status === 'active',
            ).length
            return (
              <motion.section
                key={entry.folder.id}
                initial={{ opacity: 0, y: 8 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: index * 0.04 }}
                className="panel overflow-hidden"
              >
                <div className="p-4 border-b border-border/60 flex flex-wrap items-start justify-between gap-3">
                  <div className="min-w-0">
                    <p className="font-mono text-xs text-accent-cyan">{entry.case.case_reference}</p>
                    <h2 className="font-mono text-sm font-semibold text-text-primary mt-1 break-words">
                      {entry.folder.folder_name}
                    </h2>
                    <p className="font-mono text-[10px] text-text-muted mt-1">
                      {entry.case.title} · {entry.evidence.length} item{entry.evidence.length === 1 ? '' : 's'}
                    </p>
                  </div>
                  <div className="flex flex-wrap gap-2">
                    <Button
                      size="sm"
                      variant="outline"
                      onClick={() => navigate('/evidence/register', {
                        state: {
                          caseId: entry.case.id,
                          folderId: entry.folder.id,
                          nextEvidenceNumber: entry.evidence.length + 1,
                        },
                      })}
                      disabled={entry.case.status !== 'open'}
                      title={entry.case.status !== 'open' ? 'Reopen this case to add evidence' : undefined}
                      className="border-accent-cyan/30 text-accent-cyan hover:bg-accent-cyan/10 font-mono text-[10px] flex-shrink-0"
                    >
                      <Plus className="w-3 h-3 mr-1" />
                      Add documents
                    </Button>
                    <Button
                      size="sm"
                      onClick={() => openTransfer(entry)}
                      disabled={eligibleCount === 0 || !analystsQuery.data?.length}
                      className="btn-cyber font-mono text-[10px] flex-shrink-0"
                    >
                      <Send className="w-3 h-3 mr-1.5" />
                      Send {eligibleCount ? `${eligibleCount} item${eligibleCount === 1 ? '' : 's'}` : 'folder'}
                    </Button>
                  </div>
                </div>
                {!entry.evidence.length ? (
                  <p className="p-4 font-mono text-xs text-text-muted">No evidence in this folder yet.</p>
                ) : (
                  <div className="divide-y divide-border/40">
                    {entry.evidence.map(item => (
                      <div key={item.id} className="px-4 py-3 flex flex-wrap items-center justify-between gap-2">
                        <div className="min-w-0">
                          <p className="font-mono text-xs text-text-primary truncate">{item.original_filename}</p>
                          <p className="font-mono text-[10px] text-text-muted mt-1">
                            {formatBytes(item.file_size)} · Collected {formatDate(item.collection_date)}
                          </p>
                        </div>
                        <div className="flex items-center gap-2">
                          <IntegrityBadge status={item.integrity_status} />
                          <LifecycleBadge status={item.lifecycle_status} />
                        </div>
                      </div>
                    ))}
                  </div>
                )}
              </motion.section>
            )
          })}
        </div>
      )}

      <Dialog open={!!selectedFolder} onOpenChange={open => { if (!open && !sendMutation.isPending) setSelectedFolder(null) }}>
        <DialogContent className="bg-bg-elevated border-border max-w-lg">
          <DialogHeader>
            <DialogTitle className="font-mono text-text-primary tracking-wider">TRANSFER EVIDENCE FOLDER</DialogTitle>
          </DialogHeader>
          {selectedFolder && (
            <div className="space-y-4">
              <div className="rounded border border-border/60 bg-bg-primary p-3 font-mono text-xs">
                <p className="text-accent-cyan">{selectedFolder.case.case_reference}</p>
                <p className="text-text-primary mt-1">{selectedFolder.folder.folder_name}</p>
                <p className="text-text-muted mt-1">
                  {eligibleItems.length} eligible file{eligibleItems.length === 1 ? '' : 's'} will be sent as separate custody requests.
                </p>
              </div>
              <div className="space-y-1.5">
                <Label className="font-mono text-xs text-text-muted">ANALYST *</Label>
                <Select value={analystId} onValueChange={setAnalystId}>
                  <SelectTrigger className="font-mono text-xs bg-bg-primary border-border text-text-primary">
                    <SelectValue placeholder="Select an active analyst" />
                  </SelectTrigger>
                  <SelectContent className="bg-bg-elevated border-border font-mono text-xs">
                    {analystsQuery.data?.map(analyst => (
                      <SelectItem key={analyst.id} value={analyst.id}>{analyst.username}</SelectItem>
                    ))}
                  </SelectContent>
                </Select>
              </div>
              <div className="space-y-1.5">
                <Label className="font-mono text-xs text-text-muted">TRANSFER REASON *</Label>
                <Textarea
                  value={reason}
                  onChange={event => setReason(event.target.value)}
                  maxLength={1000}
                  className="font-mono text-xs bg-bg-primary border-border text-text-primary min-h-20"
                />
              </div>
              <div className="space-y-1.5">
                <Label className="font-mono text-xs text-text-muted">NOTES</Label>
                <Textarea
                  value={notes}
                  onChange={event => setNotes(event.target.value)}
                  maxLength={2000}
                  placeholder="Optional handover details"
                  className="font-mono text-xs bg-bg-primary border-border text-text-primary min-h-16"
                />
              </div>
            </div>
          )}
          <DialogFooter>
            <Button type="button" variant="outline" onClick={() => setSelectedFolder(null)} disabled={sendMutation.isPending}
              className="border-border text-text-muted font-mono text-xs">
              Cancel
            </Button>
            <Button
              type="button"
              onClick={handleTransfer}
              disabled={sendMutation.isPending || !analystId || !reason.trim() || eligibleItems.length === 0}
              className="btn-cyber font-mono text-xs"
            >
              <Send className="w-3.5 h-3.5 mr-1.5" />
              {sendMutation.isPending ? 'Sending…' : `Send ${eligibleItems.length} item${eligibleItems.length === 1 ? '' : 's'}`}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  )
}
