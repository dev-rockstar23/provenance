import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { z } from 'zod'
import { Plus, Key, ChevronDown } from 'lucide-react'
import { motion } from 'motion/react'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogFooter } from '@/components/ui/dialog'
import { DropdownMenu, DropdownMenuContent, DropdownMenuItem, DropdownMenuTrigger } from '@/components/ui/dropdown-menu'
import { Skeleton } from '@/components/ui/skeleton'
import { KeyBadge } from '@/components/shared/StatusBadge'
import { api } from '@/api'
import { formatDateTime } from '@/lib/utils'
import { toast } from 'sonner'
import type { KeyStatus } from '@/api/types'

const schema = z.object({
  label: z.string().min(3, 'Min 3 chars'),
  scope: z.string().min(1, 'Select scope'),
})

const SCOPES = ['evidence-encryption', 'audit-signing', 'report-signing', 'transfer-signing']

export default function KeyManagement() {
  const [createOpen, setCreateOpen] = useState(false)
  const queryClient = useQueryClient()

  const { data, isLoading } = useQuery({
    queryKey: ['admin-keys'],
    queryFn: () => api.admin.listKeys(),
  })

  const form = useForm({ resolver: zodResolver(schema) })

  const createMutation  = useMutation({ mutationFn: (d: { label: string; scope: string }) => api.admin.createKey(d),   onSuccess: () => { queryClient.invalidateQueries({ queryKey: ['admin-keys'] }); toast.success('Key created'); form.reset(); setCreateOpen(false) } })
  const rotateMutation  = useMutation({ mutationFn: (uid: string) => api.admin.rotateKey(uid),  onSuccess: () => { queryClient.invalidateQueries({ queryKey: ['admin-keys'] }); toast.success('Key rotated — new version active') } })
  const revokeMutation  = useMutation({ mutationFn: (uid: string) => api.admin.revokeKey(uid),  onSuccess: () => { queryClient.invalidateQueries({ queryKey: ['admin-keys'] }); toast.warning('Key revoked') } })
  const retireMutation  = useMutation({ mutationFn: (uid: string) => api.admin.retireKey(uid),  onSuccess: () => { queryClient.invalidateQueries({ queryKey: ['admin-keys'] }); toast.info('Key retired') } })

  function getActions(status: KeyStatus, uid: string) {
    const actions = []
    if (status === 'active')   actions.push({ label: 'Revoke', fn: () => revokeMutation.mutate(uid), destructive: true })
    if (status === 'assigned') actions.push({ label: 'Rotate (new version)', fn: () => rotateMutation.mutate(uid) }, { label: 'Revoke', fn: () => revokeMutation.mutate(uid), destructive: true })
    if (status === 'revoked')  actions.push({ label: 'Retire', fn: () => retireMutation.mutate(uid) })
    return actions
  }

  return (
    <div className="p-6 space-y-5">
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-2">
          <Key className="w-5 h-5 text-accent-cyan" />
          <h1 className="font-mono text-xl font-semibold text-text-primary tracking-widest">KEY MANAGEMENT</h1>
          {data && <span className="px-2 py-0.5 rounded bg-accent-cyan/15 text-accent-cyan text-xs font-mono border border-accent-cyan/30">{data.total}</span>}
        </div>
        <Button onClick={() => setCreateOpen(true)} className="btn-cyber font-mono text-xs tracking-wider">
          <Plus className="w-3.5 h-3.5 mr-1.5" /> Create Key
        </Button>
      </div>

      <div className="panel overflow-x-auto">
        <table className="w-full">
          <thead>
            <tr className="border-b border-border bg-bg-secondary">
              {['KEY UID','LABEL','SCOPE','VERSION','STATUS','ASSIGNED','CREATED','ACTIONS'].map(h => (
                <th key={h} className="text-left px-4 py-3 font-mono text-[10px] text-text-muted tracking-widest font-normal whitespace-nowrap">{h}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {isLoading
              ? Array.from({ length: 4 }).map((_, i) => (
                  <tr key={i} className="border-b border-border/40">
                    {Array.from({ length: 8 }).map((_, j) => (
                      <td key={j} className="px-4 py-3"><Skeleton className="h-4 bg-bg-surface/50" /></td>
                    ))}
                  </tr>
                ))
              : data?.items.map((key, i) => {
                  const actions = getActions(key.status, key.key_uid)
                  return (
                    <motion.tr key={key.id} initial={{ opacity: 0 }} animate={{ opacity: 1 }} transition={{ delay: i * 0.05 }}
                      className="border-b border-border/40 hover:bg-bg-elevated/50 transition-colors">
                      <td className="px-4 py-3 font-mono text-[10px] text-text-code">{key.key_uid.slice(0, 20)}...</td>
                      <td className="px-4 py-3 font-mono text-xs text-text-primary">{key.label}</td>
                      <td className="px-4 py-3 font-mono text-xs text-text-muted">{key.scope}</td>
                      <td className="px-4 py-3 font-mono text-xs text-text-primary text-center">v{key.version}</td>
                      <td className="px-4 py-3"><KeyBadge status={key.status} /></td>
                      <td className="px-4 py-3 font-mono text-[10px] text-text-muted">
                        {key.assigned_officer_user?.username ?? '—'} / {key.assigned_analyst_user?.username ?? '—'}
                      </td>
                      <td className="px-4 py-3 font-mono text-[10px] text-text-muted whitespace-nowrap">{formatDateTime(key.created_at)}</td>
                      <td className="px-4 py-3">
                        {actions.length > 0 && (
                          <DropdownMenu>
                            <DropdownMenuTrigger asChild>
                              <Button variant="ghost" size="sm" className="p-1 h-auto text-text-muted hover:text-text-primary">
                                <ChevronDown className="w-3.5 h-3.5" />
                              </Button>
                            </DropdownMenuTrigger>
                            <DropdownMenuContent className="bg-bg-elevated border-border font-mono text-xs">
                              {actions.map(a => (
                                <DropdownMenuItem key={a.label} onClick={a.fn}
                                  className={(a as { destructive?: boolean }).destructive ? 'text-critical focus:text-critical focus:bg-critical/10' : 'text-text-primary'}>
                                  {a.label}
                                </DropdownMenuItem>
                              ))}
                            </DropdownMenuContent>
                          </DropdownMenu>
                        )}
                      </td>
                    </motion.tr>
                  )
                })}
          </tbody>
        </table>
      </div>

      <Dialog open={createOpen} onOpenChange={setCreateOpen}>
        <DialogContent className="bg-bg-elevated border-border max-w-sm">
          <DialogHeader>
            <DialogTitle className="font-mono text-text-primary tracking-wider">CREATE KEY RECORD</DialogTitle>
          </DialogHeader>
          <form onSubmit={form.handleSubmit(d => createMutation.mutate(d as { label: string; scope: string }))} className="space-y-4">
            <div className="space-y-1.5">
              <Label className="font-mono text-xs text-text-muted">LABEL *</Label>
              <Input {...form.register('label')} placeholder="Human-readable key label" className="font-mono text-xs bg-bg-primary border-border text-text-primary focus:border-accent-cyan" />
            </div>
            <div className="space-y-1.5">
              <Label className="font-mono text-xs text-text-muted">SCOPE *</Label>
              <Select onValueChange={v => form.setValue('scope', v)}>
                <SelectTrigger className="font-mono text-xs bg-bg-primary border-border text-text-primary"><SelectValue placeholder="Select scope" /></SelectTrigger>
                <SelectContent className="bg-bg-elevated border-border font-mono text-xs">
                  {SCOPES.map(s => <SelectItem key={s} value={s}>{s}</SelectItem>)}
                </SelectContent>
              </Select>
            </div>
            <DialogFooter>
              <Button type="button" variant="outline" onClick={() => setCreateOpen(false)} className="border-border text-text-muted font-mono text-xs">Cancel</Button>
              <Button type="submit" disabled={createMutation.isPending} className="btn-cyber font-mono text-xs">Create Key</Button>
            </DialogFooter>
          </form>
        </DialogContent>
      </Dialog>
    </div>
  )
}
