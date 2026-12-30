/**
 * Evidence Registration — Folder-based workflow
 *
 * Flow:
 *  Step 1 — Select or create an Evidence Folder (location + date/time)
 *  Step 2 — Upload evidence file + fill item details
 *  Step 3 — Processing animation (SHA-256 fingerprint reveal)
 *  Step 4 — Success: shows hash + option to add more to same folder
 *
 * Evidence items are numbered EVD-001, EVD-002, ... within each folder.
 * Officer can add more items to an existing folder at any time.
 * Officer can view all submitted evidence via Evidence Registry.
 */
import { useState, useRef, useEffect } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { useLocation, useNavigate } from 'react-router-dom'
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { z } from 'zod'
import {
  FolderOpen, Plus, Upload, FileText, ChevronRight,
  CheckCircle2, Shield, ArrowLeft, Package
} from 'lucide-react'
import { motion, AnimatePresence } from 'motion/react'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Textarea } from '@/components/ui/textarea'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { Progress } from '@/components/ui/progress'
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogFooter } from '@/components/ui/dialog'
import { api } from '@/api'
import DecryptedText from '@/components/react-bits/DecryptedText/DecryptedText'
import Scanner from '@/components/react-bits/Scanner/Scanner'
import ElectricBorder from '@/components/react-bits/ElectricBorder/ElectricBorder'
import ShinyText from '@/components/react-bits/ShinyText/ShinyText'
import HashDisplay from '@/components/shared/HashDisplay'
import { formatBytes, formatDate } from '@/lib/utils'
import { cn } from '@/lib/utils'
import { toast } from 'sonner'
import type { EvidenceFolder, Case } from '@/api/types'

const CATEGORIES = ['Document', 'Image', 'Video', 'Audio', 'Script', 'Log', 'Network', 'Memory', 'Database', 'Other']

// Schema for creating a new folder — case_id handled via state, not form field
const folderSchema = z.object({
  folder_name: z.string().min(3, 'Folder name must be at least 3 characters')
    .max(100, 'Max 100 characters'),
  location: z.string().min(1, 'Location is required'),
  collection_date: z.string().min(1, 'Date is required'),
})

// Schema for each evidence item
const evidenceSchema = z.object({
  evidence_number: z.string().min(1, 'Evidence number is required'),
  description: z.string().min(1, 'Description is required').max(2000),
  category: z.string().min(1, 'Select a category'),
  collection_date: z.string().min(1, 'Date is required'),
  collection_location: z.string().optional(),
  notes: z.string().optional(),
})

type FolderForm   = z.infer<typeof folderSchema>  // no case_id — taken from selectedCase state
type EvidenceForm = z.infer<typeof evidenceSchema>
type Step = 'select-folder' | 'create-folder' | 'upload-evidence' | 'processing' | 'success'

interface FolderPrefill {
  caseId?: string
  folderId?: string
  nextEvidenceNumber?: number
}

export default function RegisterEvidence() {
  const navigate = useNavigate()
  const location = useLocation()
  const queryClient = useQueryClient()
  const fileInputRef = useRef<HTMLInputElement>(null)
  const folderPrefill = location.state as FolderPrefill | null

  const [step, setStep] = useState<Step>('select-folder')
  const [selectedCase, setSelectedCase] = useState<Case | null>(null)
  const [selectedFolder, setSelectedFolder] = useState<EvidenceFolder | null>(null)
  const [file, setFile] = useState<File | null>(null)
  const [dragOver, setDragOver] = useState(false)
  const [processingStep, setProcessingStep] = useState(0)
  const [registered, setRegistered] = useState<{ sha256: string; uid: string; number: string } | null>(null)
  const [evidenceCount, setEvidenceCount] = useState(1)

  const folderForm   = useForm<FolderForm>({
    resolver: zodResolver(folderSchema),
    defaultValues: { folder_name: '', location: '', collection_date: '' },
  })
  const evidenceForm = useForm<EvidenceForm>({
    resolver: zodResolver(evidenceSchema),
    defaultValues: { evidence_number: 'EVD-001' },
  })

  // Load cases
  const { data: casesData } = useQuery({
    queryKey: ['cases'],
    queryFn: () => api.cases.list(),
  })

  // Load folders for selected case
  const { data: foldersData, refetch: refetchFolders } = useQuery({
    queryKey: ['folders', selectedCase?.id],
    queryFn: () => api.evidence.getFolders(selectedCase!.id),
    enabled: !!selectedCase,
  })

  useEffect(() => {
    if (!folderPrefill?.caseId || !casesData) return
    const targetCase = casesData.items.find(c => c.id === folderPrefill.caseId)
    if (!targetCase || targetCase.status !== 'open') {
      toast.error('The selected case is unavailable for evidence registration')
      return
    }
    setSelectedCase(targetCase)
    setSelectedFolder(null)
    setStep('select-folder')
  }, [casesData, folderPrefill?.caseId])

  useEffect(() => {
    if (!folderPrefill?.folderId || !selectedCase || !foldersData) return
    const targetFolder = foldersData.find(folder => folder.id === folderPrefill.folderId)
    if (!targetFolder) {
      toast.error('The selected evidence folder could not be found')
      return
    }
    const nextNumber = folderPrefill.nextEvidenceNumber ?? 1
    setSelectedFolder(targetFolder)
    setEvidenceCount(nextNumber)
    evidenceForm.reset({ evidence_number: `EVD-${String(nextNumber).padStart(3, '0')}` })
    setStep('upload-evidence')
  }, [evidenceForm, folderPrefill?.folderId, folderPrefill?.nextEvidenceNumber, foldersData, selectedCase])

  // ── Create folder mutation ────────────────────────────────────────────────
  const createFolderMutation = useMutation({
    mutationFn: (data: FolderForm) => {
      if (!selectedCase) throw new Error('No case selected')
      return api.cases.createFolder(selectedCase.id, {
        folder_name: `${data.folder_name} | ${data.location} | ${data.collection_date}`,
      })
    },
    onSuccess: (folder) => {
      refetchFolders()
      setSelectedFolder(folder)
      setStep('upload-evidence')
      toast.success('Evidence folder created')
    },
    onError: (err: unknown) => {
      const msg = err && typeof err === 'object' && 'message' in err
        ? (err as { message: string }).message : 'Failed to create folder'
      toast.error(`Folder creation failed: ${msg}`)
    },
  })

  // ── Register evidence mutation ─────────────────────────────────────────────
  const registerMutation = useMutation({
    mutationFn: async (data: EvidenceForm) => {
      if (!file || !selectedFolder || !selectedCase) throw new Error('Missing required data')

      // Build FormData — the backend expects multipart/form-data
      const formData = new FormData()
      formData.append('file', file, file.name)
      formData.append('case_id', selectedCase.id)
      formData.append('folder_id', selectedFolder.id)
      formData.append('category', data.category)
      formData.append('collection_date', data.collection_date)
      formData.append('description', `[${data.evidence_number}] ${data.description}${data.notes ? '\n\nNotes: ' + data.notes : ''}`)
      if (data.collection_location) {
        formData.append('collection_location', data.collection_location)
      }

      return api.evidence.register(formData as unknown as FormData)
    },
    onMutate: () => {
      setStep('processing')
      setProcessingStep(0)
    },
    onSuccess: (evidence) => {
      setProcessingStep(4)
      setRegistered({
        sha256: evidence.sha256_hash,
        uid: evidence.evidence_uid,
        number: evidenceForm.getValues('evidence_number'),
      })
      queryClient.invalidateQueries({ queryKey: ['evidence'] })
      queryClient.invalidateQueries({ queryKey: ['officer-folder-evidence'] })
      setTimeout(() => setStep('success'), 800)
    },
    onError: (err: unknown) => {
      setStep('upload-evidence')
      setProcessingStep(0)
      const msg = err && typeof err === 'object' && 'message' in err
        ? (err as { message: string }).message : 'Registration failed'
      toast.error(`Evidence registration failed: ${msg}`)
    },
  })

  // Auto-advance processing animation
  const runProcessingAnimation = async () => {
    setProcessingStep(1)
    await delay(600)
    setProcessingStep(2)
    await delay(700)
    setProcessingStep(3)
    await delay(600)
  }

  const delay = (ms: number) => new Promise(r => setTimeout(r, ms))

  function handleFileSelect(e: React.ChangeEvent<HTMLInputElement>) {
    const f = e.target.files?.[0]
    if (f) setFile(f)
  }

  function handleDrop(e: React.DragEvent) {
    e.preventDefault()
    setDragOver(false)
    const f = e.dataTransfer.files[0]
    if (f) setFile(f)
  }

  function addAnotherEvidence() {
    const next = evidenceCount + 1
    setEvidenceCount(next)
    const num = `EVD-${String(next).padStart(3, '0')}`
    evidenceForm.reset({
      evidence_number: num,
      description: '',
      category: '',
      collection_date: evidenceForm.getValues('collection_date'),
      collection_location: evidenceForm.getValues('collection_location'),
      notes: '',
    })
    setFile(null)
    setRegistered(null)
    setStep('upload-evidence')
    setProcessingStep(0)
  }

  async function handleEvidenceSubmit(data: EvidenceForm) {
    await runProcessingAnimation()
    registerMutation.mutate(data)
  }

  const folders = foldersData ?? []

  return (
    <div className="relative p-6 space-y-5">
      {/* Scanner overlay during processing */}
      <AnimatePresence>
        {step === 'processing' && (
          <motion.div
            initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }}
            className="fixed inset-0 z-20 pointer-events-none"
          >
            <Scanner className="absolute inset-0" color1="#00D1FF" opacity={0.06} speed={1.5} />
          </motion.div>
        )}
      </AnimatePresence>

      {/* Header */}
      <div className="flex items-center gap-3">
        <button
          onClick={() => navigate('/evidence')}
          className="flex items-center gap-1.5 text-text-muted hover:text-accent-cyan transition-colors font-mono text-xs"
        >
          <ArrowLeft className="w-3.5 h-3.5" />
          Evidence Registry
        </button>
        <span className="text-text-muted/40 font-mono">·</span>
        <div className="flex items-center gap-2">
          <Package className="w-5 h-5 text-accent-cyan" />
          <h1 className="font-mono text-lg font-semibold text-text-primary tracking-widest">
            REGISTER EVIDENCE
          </h1>
        </div>
      </div>

      {/* Progress indicator */}
      <div className="flex items-center gap-2 font-mono text-[10px]">
        {[
          { key: 'select-folder', label: '1. SELECT FOLDER' },
          { key: 'upload-evidence', label: '2. ADD EVIDENCE' },
          { key: 'processing', label: '3. PROCESSING' },
          { key: 'success', label: '4. COMPLETE' },
        ].map((s, i) => {
          const steps: Step[] = ['select-folder', 'create-folder', 'upload-evidence', 'processing', 'success']
          const currentIdx = steps.indexOf(step)
          const stepIdx = steps.indexOf(s.key as Step)
          const done = currentIdx > stepIdx
          const active = s.key === step || (s.key === 'select-folder' && step === 'create-folder')
          return (
            <div key={s.key} className="flex items-center gap-2">
              {i > 0 && <ChevronRight className="w-3 h-3 text-text-muted/30" />}
              <span className={cn(
                'px-2 py-1 rounded tracking-wider',
                done ? 'text-verified bg-verified/10 border border-verified/20' :
                active ? 'text-accent-cyan bg-accent-cyan/10 border border-accent-cyan/20' :
                'text-text-muted',
              )}>
                {done ? '✓ ' : ''}{s.label}
              </span>
            </div>
          )
        })}
      </div>

      <AnimatePresence mode="wait">

        {/* ── STEP 1: Select or create folder ── */}
        {(step === 'select-folder' || step === 'create-folder') && (
          <motion.div key="step1"
            initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0 }}
            className="space-y-4">

            {/* Case selector */}
            <div className="panel p-5 space-y-3">
              <h2 className="font-mono text-xs text-text-muted tracking-widest uppercase flex items-center gap-2">
                <FolderOpen className="w-4 h-4 text-accent-cyan" />
                Step 1: Select Evidence Folder
              </h2>

              <div className="space-y-1.5">
                <Label className="font-mono text-xs text-text-muted tracking-wider">CASE *</Label>
                <Select value={selectedCase?.id ?? ''} onValueChange={v => {
                  const c = casesData?.items.find(x => x.id === v)
                  setSelectedCase(c ?? null)
                  setSelectedFolder(null)
                }}>
                  <SelectTrigger className="font-mono text-xs bg-bg-primary border-border text-text-primary">
                    <SelectValue placeholder="Select investigation case" />
                  </SelectTrigger>
                  <SelectContent className="bg-bg-elevated border-border font-mono text-xs">
                    {casesData?.items.filter(c => c.status === 'open').map(c => (
                      <SelectItem key={c.id} value={c.id}>
                        {c.case_reference} — {c.title}
                      </SelectItem>
                    ))}
                  </SelectContent>
                </Select>
              </div>

              {selectedCase && (
                <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }} className="space-y-3">
                  <p className="font-mono text-xs text-text-muted tracking-wider">EXISTING FOLDERS IN THIS CASE</p>

                  {folders.length === 0 ? (
                    <p className="text-text-muted font-mono text-xs text-center py-4 border border-dashed border-border rounded">
                      No folders yet — create the first one below
                    </p>
                  ) : (
                    <div className="space-y-2">
                      {folders.map(folder => (
                        <button
                          key={folder.id}
                          onClick={() => { setSelectedFolder(folder); setStep('upload-evidence') }}
                          className={cn(
                            'w-full text-left p-3 rounded border font-mono text-xs transition-all',
                            selectedFolder?.id === folder.id
                              ? 'border-accent-cyan/50 bg-accent-cyan/5 text-accent-cyan'
                              : 'border-border hover:border-accent-cyan/30 text-text-primary',
                          )}
                        >
                          <div className="flex items-center gap-2">
                            <FolderOpen className="w-3.5 h-3.5" />
                            <span>{folder.folder_name}</span>
                          </div>
                          <p className="text-text-muted text-[10px] mt-1 ml-5">
                            Created {formatDate(folder.created_at)}
                          </p>
                        </button>
                      ))}
                    </div>
                  )}

                  {/* Create new folder */}
                  {step === 'create-folder' ? (
                    <div className="panel-elevated p-4 space-y-3">
                      <p className="font-mono text-xs text-accent-cyan tracking-wider">NEW EVIDENCE FOLDER</p>
                      <form onSubmit={folderForm.handleSubmit(d => {
                        createFolderMutation.mutate(d)
                      })} className="space-y-3">
                        <div className="grid grid-cols-2 gap-3">
                          <div className="col-span-2 space-y-1">
                            <Label className="font-mono text-[10px] text-text-muted tracking-wider">FOLDER NAME (location identifier) *</Label>
                            <Input
                              {...folderForm.register('folder_name')}
                              placeholder="e.g. Scene Alpha, Server Room B, Victim Device"
                              className="font-mono text-xs bg-bg-primary border-border text-text-primary focus:border-accent-cyan"
                            />
                            {folderForm.formState.errors.folder_name && (
                              <p className="text-critical text-[10px] font-mono">{folderForm.formState.errors.folder_name.message}</p>
                            )}
                          </div>
                          <div className="space-y-1">
                            <Label className="font-mono text-[10px] text-text-muted tracking-wider">COLLECTION LOCATION *</Label>
                            <Input
                              {...folderForm.register('location')}
                              placeholder="Physical address or digital source"
                              className="font-mono text-xs bg-bg-primary border-border text-text-primary focus:border-accent-cyan"
                            />
                            {folderForm.formState.errors.location && (
                              <p className="text-critical text-[10px] font-mono">{folderForm.formState.errors.location.message}</p>
                            )}
                          </div>
                          <div className="space-y-1">
                            <Label className="font-mono text-[10px] text-text-muted tracking-wider">COLLECTION DATE *</Label>
                            <Input
                              {...folderForm.register('collection_date')}
                              type="date"
                              max={new Date().toISOString().split('T')[0]}
                              className="font-mono text-xs bg-bg-primary border-border text-text-primary focus:border-accent-cyan"
                            />
                          </div>
                        </div>
                        <div className="flex gap-2">
                          <Button type="button" variant="outline" onClick={() => setStep('select-folder')}
                            className="border-border text-text-muted font-mono text-xs">Cancel</Button>
                          <Button type="submit" disabled={createFolderMutation.isPending}
                            className="btn-cyber font-mono text-xs tracking-wider flex-1">
                            {createFolderMutation.isPending ? 'Creating...' : 'CREATE FOLDER →'}
                          </Button>
                        </div>
                      </form>
                    </div>
                  ) : (
                    <Button
                      onClick={() => setStep('create-folder')}
                      variant="outline"
                      className="w-full border-dashed border-border/60 text-text-muted hover:border-accent-cyan/40 font-mono text-xs"
                    >
                      <Plus className="w-3.5 h-3.5 mr-1.5" />
                      Create New Evidence Folder
                    </Button>
                  )}
                </motion.div>
              )}
            </div>
          </motion.div>
        )}

        {/* ── STEP 2: Upload evidence ── */}
        {step === 'upload-evidence' && selectedFolder && (
          <motion.div key="step2"
            initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0 }}
            className="space-y-4">

            {/* Folder info banner */}
            <div className="panel p-3 flex items-center gap-3">
              <FolderOpen className="w-4 h-4 text-accent-cyan flex-shrink-0" />
              <div className="flex-1 min-w-0">
                <p className="font-mono text-xs text-accent-cyan">{selectedFolder.folder_name}</p>
                <p className="font-mono text-[10px] text-text-muted">
                  Case: {selectedCase?.case_reference} · Adding item {evidenceCount}
                </p>
              </div>
              <button
                onClick={() => { setStep('select-folder'); setSelectedFolder(null) }}
                className="text-text-muted hover:text-text-primary font-mono text-[10px] transition-colors"
              >
                Change folder
              </button>
            </div>

            {/* File dropzone */}
            <ElectricBorder
              active={dragOver}
              color="#00D1FF"
              arcs={4}
              intensity={0.6}
              borderRadius={8}
            >
              <div
                onDragOver={e => { e.preventDefault(); setDragOver(true) }}
                onDragLeave={() => setDragOver(false)}
                onDrop={handleDrop}
                onClick={() => !file && fileInputRef.current?.click()}
                className={cn(
                  'rounded-lg border-2 border-dashed transition-all p-6',
                  'flex flex-col items-center justify-center gap-3 cursor-pointer min-h-32',
                  file ? 'border-verified/40 bg-verified/5' : 'border-border hover:border-accent-cyan/50',
                )}
              >
                {file ? (
                  <>
                    <FileText className="w-8 h-8 text-verified" />
                    <div className="text-center">
                      <p className="font-mono text-sm text-text-primary">{file.name}</p>
                      <p className="font-mono text-xs text-text-muted">{formatBytes(file.size)} · {file.type || 'Unknown type'}</p>
                    </div>
                    <Button
                      type="button"
                      variant="outline"
                      size="sm"
                      onClick={e => { e.stopPropagation(); setFile(null) }}
                      className="border-border text-text-muted font-mono text-xs"
                    >
                      Change File
                    </Button>
                  </>
                ) : (
                  <>
                    <Upload className={cn('w-8 h-8', dragOver ? 'text-accent-cyan' : 'text-text-muted')} />
                    <p className="font-mono text-sm text-text-primary">Drop evidence file here or click to browse</p>
                    <p className="font-mono text-[10px] text-text-muted/50">
                      PDF, Images, Video, Audio, Documents, ZIP, Logs, PCAP · Max 500MB
                    </p>
                  </>
                )}
              </div>
            </ElectricBorder>
            <input ref={fileInputRef} type="file" className="hidden" onChange={handleFileSelect} />

            {/* Evidence details form */}
            <form onSubmit={evidenceForm.handleSubmit(handleEvidenceSubmit)} className="panel p-5 space-y-4">
              <h3 className="font-mono text-xs text-text-muted tracking-widest uppercase">Evidence Item Details</h3>

              <div className="grid grid-cols-2 gap-4">
                <div className="space-y-1.5">
                  <Label className="font-mono text-xs text-text-muted tracking-wider">EVIDENCE NUMBER *</Label>
                  <Input
                    {...evidenceForm.register('evidence_number')}
                    placeholder="EVD-001"
                    className="font-mono text-xs bg-bg-primary border-border text-text-primary focus:border-accent-cyan"
                  />
                  <p className="font-mono text-[9px] text-text-muted/60">Auto-numbered. Edit if needed.</p>
                  {evidenceForm.formState.errors.evidence_number && (
                    <p className="text-critical text-[10px] font-mono">{evidenceForm.formState.errors.evidence_number.message}</p>
                  )}
                </div>

                <div className="space-y-1.5">
                  <Label className="font-mono text-xs text-text-muted tracking-wider">CATEGORY *</Label>
                  <Select onValueChange={v => evidenceForm.setValue('category', v)}>
                    <SelectTrigger className="font-mono text-xs bg-bg-primary border-border text-text-primary">
                      <SelectValue placeholder="Select category" />
                    </SelectTrigger>
                    <SelectContent className="bg-bg-elevated border-border font-mono text-xs">
                      {CATEGORIES.map(c => <SelectItem key={c} value={c}>{c}</SelectItem>)}
                    </SelectContent>
                  </Select>
                  {evidenceForm.formState.errors.category && (
                    <p className="text-critical text-[10px] font-mono">{evidenceForm.formState.errors.category.message}</p>
                  )}
                </div>

                <div className="space-y-1.5">
                  <Label className="font-mono text-xs text-text-muted tracking-wider">COLLECTION DATE *</Label>
                  <Input
                    {...evidenceForm.register('collection_date')}
                    type="date"
                    max={new Date().toISOString().split('T')[0]}
                    className="font-mono text-xs bg-bg-primary border-border text-text-primary focus:border-accent-cyan"
                  />
                  {evidenceForm.formState.errors.collection_date && (
                    <p className="text-critical text-[10px] font-mono">{evidenceForm.formState.errors.collection_date.message}</p>
                  )}
                </div>

                <div className="space-y-1.5">
                  <Label className="font-mono text-xs text-text-muted tracking-wider">SPECIFIC LOCATION</Label>
                  <Input
                    {...evidenceForm.register('collection_location')}
                    placeholder="Exact location, device ID, etc."
                    className="font-mono text-xs bg-bg-primary border-border text-text-primary focus:border-accent-cyan"
                  />
                </div>
              </div>

              <div className="space-y-1.5">
                <Label className="font-mono text-xs text-text-muted tracking-wider">DESCRIPTION *</Label>
                <Textarea
                  {...evidenceForm.register('description')}
                  placeholder="Describe what this evidence is, how it was found, and why it is relevant..."
                  className="font-mono text-xs bg-bg-primary border-border text-text-primary focus:border-accent-cyan min-h-20 resize-none"
                />
                {evidenceForm.formState.errors.description && (
                  <p className="text-critical text-[10px] font-mono">{evidenceForm.formState.errors.description.message}</p>
                )}
              </div>

              <div className="space-y-1.5">
                <Label className="font-mono text-xs text-text-muted tracking-wider">ADDITIONAL NOTES (optional)</Label>
                <Textarea
                  {...evidenceForm.register('notes')}
                  placeholder="Chain of custody notes, condition of evidence, any anomalies observed..."
                  className="font-mono text-xs bg-bg-primary border-border text-text-primary focus:border-accent-cyan min-h-16 resize-none"
                />
              </div>

              <Button
                type="submit"
                disabled={!file || registerMutation.isPending}
                className="w-full btn-cyber font-mono text-xs tracking-wider"
              >
                {!file ? 'SELECT A FILE FIRST' : 'REGISTER & GENERATE SHA-256 FINGERPRINT →'}
              </Button>
            </form>
          </motion.div>
        )}

        {/* ── STEP 3: Processing animation ── */}
        {step === 'processing' && (
          <motion.div key="step3"
            initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }}
            className="panel p-8 text-center space-y-6">
            <Shield className="w-12 h-12 text-accent-cyan mx-auto animate-pulse" />
            <div className="space-y-3 text-left max-w-sm mx-auto font-mono text-xs">
              {[
                { label: 'VALIDATING FILE INTEGRITY...', done: processingStep >= 1 },
                { label: 'COMPUTING SHA-256 FINGERPRINT...', done: processingStep >= 2 },
                { label: 'ENCRYPTING AES-256-GCM...', done: processingStep >= 3 },
                { label: 'SECURING TO EVIDENCE VAULT...', done: processingStep >= 4 },
              ].map(({ label, done }) => (
                <div key={label} className={cn('flex items-center gap-2', done ? 'text-verified' : 'text-text-muted')}>
                  {done
                    ? <CheckCircle2 className="w-3.5 h-3.5" />
                    : <span className="w-3.5 h-3.5 rounded-full border border-current animate-pulse inline-block flex-shrink-0" />
                  }
                  {done ? (
                    <span>{label}</span>
                  ) : (
                    <DecryptedText
                      text={label}
                      speed={40}
                      sequential
                      revealDirection="start"
                      animateOn="view"
                      className="text-accent-cyan/70"
                    />
                  )}
                </div>
              ))}
            </div>
            <Progress value={processingStep * 25} className="h-1 max-w-sm mx-auto" />
          </motion.div>
        )}

        {/* ── STEP 4: Success ── */}
        {step === 'success' && registered && (
          <motion.div key="step4"
            initial={{ opacity: 0, scale: 0.95 }} animate={{ opacity: 1, scale: 1 }}
            className="panel p-8 text-center space-y-5">
            <CheckCircle2 className="w-12 h-12 text-verified mx-auto" />
            <ShinyText
              text="EVIDENCE REGISTERED SUCCESSFULLY"
              color="#22C55E"
              shineColor="#86efac"
              glow={0.3}
              trigger="loop"
              className="font-mono text-lg font-semibold tracking-widest"
            />

            <div className="text-left max-w-lg mx-auto space-y-3">
              <div className="flex items-center gap-2 font-mono text-xs">
                <span className="text-text-muted">Evidence Number:</span>
                <span className="text-accent-cyan font-semibold">{registered.number}</span>
              </div>
              <div className="flex items-center gap-2 font-mono text-xs">
                <span className="text-text-muted">Folder:</span>
                <span className="text-text-primary">{selectedFolder?.folder_name}</span>
              </div>
              <div>
                <p className="font-mono text-[10px] text-text-muted tracking-wider mb-1">EVIDENCE UID</p>
                <p className="font-mono text-xs text-text-code break-all">{registered.uid}</p>
              </div>
              <HashDisplay hash={registered.sha256} label="SHA-256 BASELINE FINGERPRINT" />
            </div>

            <div className="flex gap-3 justify-center pt-2 flex-wrap">
              <Button
                onClick={addAnotherEvidence}
                className="btn-cyber font-mono text-xs tracking-wider"
              >
                <Plus className="w-3.5 h-3.5 mr-1.5" />
                Add Another Evidence Item to This Folder
              </Button>
              <Button
                variant="outline"
                onClick={() => navigate('/evidence')}
                className="border-border text-text-muted font-mono text-xs"
              >
                View Evidence Registry
              </Button>
              <Button
                variant="outline"
                onClick={() => { setStep('select-folder'); setSelectedFolder(null); setSelectedCase(null); setEvidenceCount(1) }}
                className="border-border text-text-muted font-mono text-xs"
              >
                Start New Folder
              </Button>
            </div>
          </motion.div>
        )}

      </AnimatePresence>
    </div>
  )
}
