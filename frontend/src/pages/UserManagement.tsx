import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { z } from 'zod'
import { Plus, Users, Unlock, UserX, UserCheck } from 'lucide-react'
import { motion } from 'motion/react'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogFooter } from '@/components/ui/dialog'
import { AlertDialog, AlertDialogAction, AlertDialogCancel, AlertDialogContent, AlertDialogDescription, AlertDialogFooter, AlertDialogHeader, AlertDialogTitle } from '@/components/ui/alert-dialog'
import { Skeleton } from '@/components/ui/skeleton'
import { RoleBadge } from '@/components/shared/StatusBadge'
import { api } from '@/api'
import { formatDateTime } from '@/lib/utils'
import { cn } from '@/lib/utils'
import { toast } from 'sonner'
import type { User, UserRole } from '@/api/types'

const schema = z.object({
  username: z.string().min(3, 'Min 3 characters'),
  email:    z.string().email('Invalid email'),
  mobile_number: z.string().optional(),
  role:     z.enum(['admin','officer','analyst'] as const),
  password: z.string().min(8, 'Min 8 characters'),
})
type FormData = z.infer<typeof schema>

export default function UserManagement() {
  const [createOpen, setCreateOpen] = useState(false)
  const [deactivateTarget, setDeactivateTarget] = useState<User | null>(null)
  const queryClient = useQueryClient()

  const { data, isLoading } = useQuery({
    queryKey: ['admin-users'],
    queryFn: () => api.admin.listUsers(),
  })

  const form = useForm<FormData>({ resolver: zodResolver(schema) })

  const createMutation = useMutation({
    mutationFn: (d: FormData) => api.admin.createUser(d),
    onSuccess: () => { queryClient.invalidateQueries({ queryKey: ['admin-users'] }); toast.success('User created'); form.reset(); setCreateOpen(false) },
    onError: (e: unknown) => toast.error((e as { message: string }).message ?? 'Failed'),
  })

  const deactivateMutation = useMutation({
    mutationFn: (id: string) => api.admin.deactivateUser(id),
    onSuccess: () => { queryClient.invalidateQueries({ queryKey: ['admin-users'] }); toast.success('Account deactivated'); setDeactivateTarget(null) },
  })

  const activateMutation = useMutation({
    mutationFn: (id: string) => api.admin.activateUser(id),
    onSuccess: () => { queryClient.invalidateQueries({ queryKey: ['admin-users'] }); toast.success('Account activated') },
  })

  const unlockMutation = useMutation({
    mutationFn: (id: string) => api.admin.unlockUser(id),
    onSuccess: () => { queryClient.invalidateQueries({ queryKey: ['admin-users'] }); toast.success('Account unlocked') },
  })

  return (
    <div className="p-6 space-y-5">
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-2">
          <Users className="w-5 h-5 text-accent-cyan" />
          <h1 className="font-mono text-xl font-semibold text-text-primary tracking-widest">USER MANAGEMENT</h1>
          {data && <span className="px-2 py-0.5 rounded bg-accent-cyan/15 text-accent-cyan text-xs font-mono border border-accent-cyan/30">{data.total}</span>}
        </div>
        <Button onClick={() => setCreateOpen(true)} className="btn-cyber font-mono text-xs tracking-wider">
          <Plus className="w-3.5 h-3.5 mr-1.5" /> New User
        </Button>
      </div>

      <div className="panel overflow-x-auto">
        <table className="w-full">
          <thead>
            <tr className="border-b border-border bg-bg-secondary">
              {['USERNAME','EMAIL','ROLE','LAST LOGIN IP','LAST LOGIN','STATUS','ACTIONS'].map(h => (
                <th key={h} className="text-left px-4 py-3 font-mono text-[10px] text-text-muted tracking-widest font-normal whitespace-nowrap">{h}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {isLoading
              ? Array.from({ length: 5 }).map((_, i) => (
                  <tr key={i} className="border-b border-border/40">
                    {Array.from({ length: 7 }).map((_, j) => (
                      <td key={j} className="px-4 py-3"><Skeleton className="h-4 bg-bg-surface/50" /></td>
                    ))}
                  </tr>
                ))
              : data?.items.map((u, i) => (
                  <motion.tr key={u.id} initial={{ opacity: 0 }} animate={{ opacity: 1 }} transition={{ delay: i * 0.03 }}
                    className="border-b border-border/40 hover:bg-bg-elevated/50 transition-colors">
                    <td className="px-4 py-3 font-mono text-xs text-text-primary">{u.username}</td>
                    <td className="px-4 py-3 font-mono text-xs text-text-muted">{u.email}</td>
                    <td className="px-4 py-3"><RoleBadge role={u.role} /></td>
                    <td className="px-4 py-3 font-mono text-xs text-text-code">{u.last_login_ip ?? '—'}</td>
                    <td className="px-4 py-3 font-mono text-xs text-text-muted whitespace-nowrap">{u.last_login_at ? formatDateTime(u.last_login_at) : '—'}</td>
                    <td className="px-4 py-3">
                      <span className={cn('font-mono text-[10px] px-1.5 py-0.5 rounded tracking-wider',
                        u.locked_until ? 'bg-warning/15 text-warning' :
                        u.is_active    ? 'bg-verified/15 text-verified' : 'bg-text-muted/15 text-text-muted')}>
                        {u.locked_until ? 'LOCKED' : u.is_active ? 'ACTIVE' : 'INACTIVE'}
                      </span>
                    </td>
                    <td className="px-4 py-3">
                      <div className="flex items-center gap-1.5">
                        {u.locked_until && (
                          <Button size="sm" variant="ghost" onClick={() => unlockMutation.mutate(u.id)} className="p-1 h-auto text-warning hover:bg-warning/10" title="Unlock">
                            <Unlock className="w-3.5 h-3.5" />
                          </Button>
                        )}
                        {u.is_active ? (
                          <Button size="sm" variant="ghost" onClick={() => setDeactivateTarget(u)} className="p-1 h-auto text-critical/70 hover:bg-critical/10" title="Deactivate">
                            <UserX className="w-3.5 h-3.5" />
                          </Button>
                        ) : (
                          <Button size="sm" variant="ghost" onClick={() => activateMutation.mutate(u.id)} className="p-1 h-auto text-verified/70 hover:bg-verified/10" title="Activate">
                            <UserCheck className="w-3.5 h-3.5" />
                          </Button>
                        )}
                      </div>
                    </td>
                  </motion.tr>
                ))}
          </tbody>
        </table>
      </div>

      {/* Create user dialog */}
      <Dialog open={createOpen} onOpenChange={setCreateOpen}>
        <DialogContent className="bg-bg-elevated border-border max-w-md">
          <DialogHeader>
            <DialogTitle className="font-mono text-text-primary tracking-wider">CREATE USER</DialogTitle>
          </DialogHeader>
          <form onSubmit={form.handleSubmit(d => createMutation.mutate(d))} className="space-y-4">
            <div className="grid grid-cols-2 gap-4">
              <div className="space-y-1.5">
                <Label className="font-mono text-xs text-text-muted">USERNAME *</Label>
                <Input {...form.register('username')} className="font-mono text-xs bg-bg-primary border-border text-text-primary focus:border-accent-cyan" />
                {form.formState.errors.username && <p className="text-critical text-[10px] font-mono">{form.formState.errors.username.message}</p>}
              </div>
              <div className="space-y-1.5">
                <Label className="font-mono text-xs text-text-muted">ROLE *</Label>
                <Select onValueChange={v => form.setValue('role', v as UserRole)}>
                  <SelectTrigger className="font-mono text-xs bg-bg-primary border-border text-text-primary"><SelectValue placeholder="Select role" /></SelectTrigger>
                  <SelectContent className="bg-bg-elevated border-border font-mono text-xs">
                    <SelectItem value="officer">Officer</SelectItem>
                    <SelectItem value="analyst">Analyst</SelectItem>
                    <SelectItem value="admin">Admin</SelectItem>
                  </SelectContent>
                </Select>
              </div>
            </div>
            <div className="space-y-1.5">
              <Label className="font-mono text-xs text-text-muted">EMAIL *</Label>
              <Input {...form.register('email')} type="email" className="font-mono text-xs bg-bg-primary border-border text-text-primary focus:border-accent-cyan" />
              {form.formState.errors.email && <p className="text-critical text-[10px] font-mono">{form.formState.errors.email.message}</p>}
            </div>
            <div className="space-y-1.5">
              <Label className="font-mono text-xs text-text-muted">MOBILE (required for Admin)</Label>
              <Input {...form.register('mobile_number')} type="tel" placeholder="10-digit mobile" className="font-mono text-xs bg-bg-primary border-border text-text-primary focus:border-accent-cyan" />
            </div>
            <div className="space-y-1.5">
              <Label className="font-mono text-xs text-text-muted">TEMPORARY PASSWORD *</Label>
              <Input {...form.register('password')} type="password" className="font-mono text-xs bg-bg-primary border-border text-text-primary focus:border-accent-cyan" />
              {form.formState.errors.password && <p className="text-critical text-[10px] font-mono">{form.formState.errors.password.message}</p>}
            </div>
            <DialogFooter>
              <Button type="button" variant="outline" onClick={() => setCreateOpen(false)} className="border-border text-text-muted font-mono text-xs">Cancel</Button>
              <Button type="submit" disabled={createMutation.isPending} className="btn-cyber font-mono text-xs">
                {createMutation.isPending ? 'Creating...' : 'Create User'}
              </Button>
            </DialogFooter>
          </form>
        </DialogContent>
      </Dialog>

      {/* Deactivate confirmation */}
      <AlertDialog open={!!deactivateTarget} onOpenChange={o => !o && setDeactivateTarget(null)}>
        <AlertDialogContent className="bg-bg-elevated border-border">
          <AlertDialogHeader>
            <AlertDialogTitle className="font-mono text-text-primary">DEACTIVATE ACCOUNT</AlertDialogTitle>
            <AlertDialogDescription className="font-mono text-xs text-text-muted">
              Deactivating <strong className="text-text-primary">{deactivateTarget?.username}</strong> will prevent them from logging in. This can be reversed.
            </AlertDialogDescription>
          </AlertDialogHeader>
          <AlertDialogFooter>
            <AlertDialogCancel className="border-border text-text-muted font-mono text-xs">Cancel</AlertDialogCancel>
            <AlertDialogAction
              onClick={() => deactivateTarget && deactivateMutation.mutate(deactivateTarget.id)}
              className="bg-critical/15 border border-critical/30 text-critical hover:bg-critical/25 font-mono text-xs"
            >
              Deactivate
            </AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>
    </div>
  )
}
