import { useNavigate } from 'react-router-dom'
import {
  CommandDialog, CommandEmpty, CommandGroup, CommandInput,
  CommandItem, CommandList,
} from '@/components/ui/command'
import {
  LayoutDashboard, Users, Key, FileText, Shield, Database,
  Upload, ArrowLeftRight, BarChart3, Heart, User, FolderOpen,
} from 'lucide-react'
import { useRole } from '@/stores/authStore'
import type { UserRole } from '@/api/types'

interface Command {
  id: string
  label: string
  description?: string
  path: string
  icon: React.ComponentType<{ className?: string }>
  roles: UserRole[]
  group: string
}

const COMMANDS: Command[] = [
  { id: 'admin-dash',    label: 'Command Centre',     description: 'Admin overview',         path: '/admin/dashboard', icon: LayoutDashboard, roles: ['admin'],            group: 'Admin' },
  { id: 'users',         label: 'User Management',    description: 'Manage system users',    path: '/admin/users',    icon: Users,           roles: ['admin'],            group: 'Admin' },
  { id: 'keys',          label: 'Key Management',     description: 'Cryptographic keys',     path: '/admin/keys',     icon: Key,             roles: ['admin'],            group: 'Admin' },
  { id: 'audit',         label: 'Audit Trail',        description: 'HMAC-chained log',       path: '/admin/audit',    icon: FileText,        roles: ['admin'],            group: 'Admin' },
  { id: 'security',      label: 'Security Monitoring',description: 'Security events',        path: '/admin/security', icon: Shield,          roles: ['admin'],            group: 'Admin' },
  { id: 'health',        label: 'System Health',      description: 'Service status',         path: '/admin/health',   icon: Heart,           roles: ['admin'],            group: 'Admin' },
  { id: 'off-dash',      label: 'Officer Dashboard',  description: 'Investigation overview', path: '/officer/dashboard', icon: LayoutDashboard, roles: ['officer'],       group: 'Officer' },
  { id: 'cases',         label: 'Cases',              description: 'Investigation cases',    path: '/cases',          icon: FolderOpen,      roles: ['officer'],          group: 'Officer' },
  { id: 'register',      label: 'Register Evidence',  description: 'Upload + fingerprint',   path: '/evidence/register', icon: Upload,       roles: ['officer'],          group: 'Officer' },
  { id: 'ana-dash',      label: 'Analyst Dashboard',  description: 'Forensics overview',     path: '/analyst/dashboard', icon: LayoutDashboard, roles: ['analyst'],       group: 'Analyst' },
  { id: 'reports',       label: 'Reports',            description: 'Generate forensic PDFs', path: '/reports',        icon: BarChart3,       roles: ['analyst'],          group: 'Analyst' },
  { id: 'evidence',      label: 'Evidence Registry',  description: 'All evidence items',     path: '/evidence',       icon: Database,        roles: ['officer','analyst','admin'], group: 'Evidence' },
  { id: 'transfers',     label: 'Custody Transfers',  description: 'Transfer management',    path: '/evidence',       icon: ArrowLeftRight,  roles: ['officer','analyst','admin'], group: 'Evidence' },
  { id: 'profile',       label: 'Profile',            description: 'Account settings',       path: '/profile',        icon: User,            roles: ['officer','analyst','admin'], group: 'Account' },
]

interface Props {
  open: boolean
  onOpenChange: (open: boolean) => void
}

export default function CommandPalette({ open, onOpenChange }: Props) {
  const role = useRole()
  const navigate = useNavigate()

  const filtered = COMMANDS.filter(cmd => role && cmd.roles.includes(role))
  const groups = [...new Set(filtered.map(c => c.group))]

  function handleSelect(path: string) {
    navigate(path)
    onOpenChange(false)
  }

  return (
    <CommandDialog open={open} onOpenChange={onOpenChange}>
      <CommandInput
        placeholder="Search commands, pages, evidence..."
        className="font-mono text-sm border-0 focus:ring-0"
      />
      <CommandList>
        <CommandEmpty className="font-mono text-xs text-text-muted py-6 text-center">
          No commands found.
        </CommandEmpty>
        {groups.map(group => (
          <CommandGroup
            key={group}
            heading={<span className="font-mono text-[10px] tracking-widest text-text-muted">{group.toUpperCase()}</span>}
          >
            {filtered
              .filter(cmd => cmd.group === group)
              .map(cmd => (
                <CommandItem
                  key={cmd.id}
                  value={cmd.label}
                  onSelect={() => handleSelect(cmd.path)}
                  className="flex items-center gap-3 cursor-pointer"
                >
                  <cmd.icon className="w-4 h-4 text-text-muted" />
                  <div className="flex-1">
                    <span className="text-sm text-text-primary">{cmd.label}</span>
                    {cmd.description && (
                      <span className="text-xs text-text-muted ml-2">{cmd.description}</span>
                    )}
                  </div>
                </CommandItem>
              ))}
          </CommandGroup>
        ))}
      </CommandList>
    </CommandDialog>
  )
}
