import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { z } from 'zod'
import { Plus, FolderOpen } from 'lucide-react'
import { motion } from 'motion/react'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Textarea } from '@/components/ui/textarea'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogFooter } from '@/components/ui/dialog'
import { Skeleton } from '@/components/ui/skeleton'
import { CaseBadge } from '@/components/shared/StatusBadge'
import { api } from '@/api'
import { formatDate } from '@/lib/utils'
import { toast } from 'sonner'

const schema = z.object({
  case_reference: z.string().min(1, 'Case reference is required'),
  title:          z.string().min(3, 'Title must be at least 3 characters'),
  description:    z.string().optional(),
  category:       z.string().min(1, 'Select a category'),
})
type FormData = z.infer<typeof schema>

const CATEGORIES = ['Cybercrime', 'Fraud', 'Data Breach', 'IP Theft', 'Identity Theft', 'Ransomware', 'Other']

export default function Cases() {
  const [open, setOpen] = useState(false)
  const queryClient = useQueryClient()

  const { data, isLoading } = useQuery({
    queryKey: ['cases'],
    queryFn: () => api.cases.list(),
  })

  const form = useForm<FormData>({ resolver: zodResolver(schema) })

  const createMutation = useMutation({
    mutationFn: (data: FormData) => api.cases.create(data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['cases'] })
      toast.success('Case created successfully')
      form.reset()
      setOpen(false)
    },
    onError: (err: unknown) => {
      const msg = err && typeof err === 'object' && 'message' in err ? (err as { message: string }).message : 'Failed to create case'
      toast.error(msg)
    },
  })

  return (
    <div className="p-6 space-y-5">
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-2">
          <FolderOpen className="w-5 h-5 text-accent-cyan" />
          <h1 className="font-mono text-xl font-semibold text-text-primary tracking-widest">
            INVESTIGATION CASES
          </h1>
          {data && (
            <span className="px-2 py-0.5 rounded bg-accent-cyan/15 text-accent-cyan text-xs font-mono border border-accent-cyan/30">
              {data.total}
            </span>
          )}
        </div>
        <Button onClick={() => setOpen(true)} className="btn-cyber font-mono text-xs tracking-wider">
          <Plus className="w-3.5 h-3.5 mr-1.5" />
          New Case
        </Button>
      </div>

      {/* Cases table */}
      <div className="panel overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full">
            <thead>
              <tr className="border-b border-border bg-bg-secondary">
                {['REFERENCE','TITLE','CATEGORY','STATUS','EVIDENCE','CREATED','ACTIONS'].map(h => (
                  <th key={h} className="text-left px-4 py-3 font-mono text-[10px] text-text-muted tracking-widest font-normal">
                    {h}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {isLoading
                ? Array.from({ length: 5 }).map((_, i) => (
                    <tr key={i} className="border-b border-border/40">
                      {Array.from({ length: 7 }).map((_, j) => (
                        <td key={j} className="px-4 py-3">
                          <Skeleton className="h-4 bg-bg-surface/50" />
                        </td>
                      ))}
                    </tr>
                  ))
                : data?.items.map((c, i) => (
                    <motion.tr
                      key={c.id}
                      initial={{ opacity: 0 }}
                      animate={{ opacity: 1 }}
                      transition={{ delay: i * 0.03 }}
                      className="border-b border-border/40 hover:bg-bg-elevated/50 transition-colors"
                    >
                      <td className="px-4 py-3 font-mono text-xs text-text-code">{c.case_reference}</td>
                      <td className="px-4 py-3 font-mono text-xs text-text-primary max-w-48 truncate">{c.title}</td>
                      <td className="px-4 py-3 font-mono text-xs text-text-muted">{c.category}</td>
                      <td className="px-4 py-3"><CaseBadge status={c.status} /></td>
                      <td className="px-4 py-3 font-mono text-xs text-text-muted text-center">{c.evidence_count ?? 0}</td>
                      <td className="px-4 py-3 font-mono text-xs text-text-muted whitespace-nowrap">{formatDate(c.created_at)}</td>
                      <td className="px-4 py-3">
                        <span className="font-mono text-xs text-text-muted/50">View</span>
                      </td>
                    </motion.tr>
                  ))
              }
            </tbody>
          </table>
        </div>
      </div>

      {/* Create case dialog */}
      <Dialog open={open} onOpenChange={setOpen}>
        <DialogContent className="bg-bg-elevated border-border max-w-md">
          <DialogHeader>
            <DialogTitle className="font-mono text-text-primary tracking-wider">NEW INVESTIGATION CASE</DialogTitle>
          </DialogHeader>
          <form onSubmit={form.handleSubmit(d => createMutation.mutate(d))} className="space-y-4">
            <div className="space-y-1.5">
              <Label className="font-mono text-xs text-text-muted tracking-wider">CASE REFERENCE *</Label>
              <Input {...form.register('case_reference')} placeholder="e.g. CYB-2026-010" className="font-mono text-xs bg-bg-primary border-border text-text-primary focus:border-accent-cyan" />
              {form.formState.errors.case_reference && <p className="text-critical text-xs font-mono">{form.formState.errors.case_reference.message}</p>}
            </div>
            <div className="space-y-1.5">
              <Label className="font-mono text-xs text-text-muted tracking-wider">TITLE *</Label>
              <Input {...form.register('title')} placeholder="Case title" className="font-mono text-xs bg-bg-primary border-border text-text-primary focus:border-accent-cyan" />
              {form.formState.errors.title && <p className="text-critical text-xs font-mono">{form.formState.errors.title.message}</p>}
            </div>
            <div className="space-y-1.5">
              <Label className="font-mono text-xs text-text-muted tracking-wider">CATEGORY *</Label>
              <Select onValueChange={v => form.setValue('category', v)}>
                <SelectTrigger className="font-mono text-xs bg-bg-primary border-border text-text-primary focus:ring-accent-cyan/20">
                  <SelectValue placeholder="Select category" />
                </SelectTrigger>
                <SelectContent className="bg-bg-elevated border-border font-mono text-xs">
                  {CATEGORIES.map(c => <SelectItem key={c} value={c}>{c}</SelectItem>)}
                </SelectContent>
              </Select>
            </div>
            <div className="space-y-1.5">
              <Label className="font-mono text-xs text-text-muted tracking-wider">DESCRIPTION</Label>
              <Textarea {...form.register('description')} placeholder="Case description (optional)" className="font-mono text-xs bg-bg-primary border-border text-text-primary focus:border-accent-cyan min-h-20 resize-none" />
            </div>
            <DialogFooter>
              <Button type="button" variant="outline" onClick={() => setOpen(false)} className="border-border text-text-muted font-mono text-xs">Cancel</Button>
              <Button type="submit" disabled={createMutation.isPending} className="btn-cyber font-mono text-xs">
                {createMutation.isPending ? 'Creating...' : 'Create Case'}
              </Button>
            </DialogFooter>
          </form>
        </DialogContent>
      </Dialog>
    </div>
  )
}
