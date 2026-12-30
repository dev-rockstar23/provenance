import { useState } from 'react'
import { NavLink, useNavigate } from 'react-router-dom'
import { motion, AnimatePresence } from 'motion/react'
import {
  LayoutDashboard, Users, Key, FileText, Shield, Activity,
  FolderOpen, Database, Upload, ArrowLeftRight, BarChart3,
  ChevronLeft, ChevronRight, LogOut, User, Heart
} from 'lucide-react'
import { cn } from '@/lib/utils'
import { useAuth } from '@/stores/authStore'
import { RoleBadge } from '@/components/shared/StatusBadge'
import { toast } from 'sonner'
import type { UserRole } from '@/api/types'

interface NavItem {
  label: string
  path: string
  icon: React.ComponentType<{ className?: string }>
  roles: UserRole[]
}

const NAV_ITEMS: NavItem[] = [
  // Admin
  { label: 'Command Centre', path: '/admin/dashboard', icon: LayoutDashboard, roles: ['admin'] },
  { label: 'User Management',path: '/admin/users',    icon: Users,           roles: ['admin'] },
  { label: 'Key Management', path: '/admin/keys',     icon: Key,             roles: ['admin'] },
  { label: 'Audit Trail',    path: '/admin/audit',    icon: FileText,        roles: ['admin'] },
  { label: 'Security',       path: '/admin/security', icon: Shield,          roles: ['admin'] },
  { label: 'System Health',  path: '/admin/health',   icon: Heart,           roles: ['admin'] },
  // Officer
  { label: 'Dashboard',       path: '/officer/dashboard', icon: LayoutDashboard, roles: ['officer'] },
  { label: 'Evidence Folders',path: '/officer/evidence-folders', icon: FolderOpen, roles: ['officer'] },
  { label: 'Cases',           path: '/cases',              icon: FolderOpen,      roles: ['officer'] },
  { label: 'Register Evidence',path: '/evidence/register', icon: Upload,          roles: ['officer'] },
  { label: 'Evidence',        path: '/evidence',           icon: Database,        roles: ['officer'] },
  // Analyst
  { label: 'Dashboard',   path: '/analyst/dashboard', icon: LayoutDashboard, roles: ['analyst'] },
  { label: 'Evidence',    path: '/evidence',           icon: Database,        roles: ['analyst'] },
  { label: 'Transfers',   path: '/evidence',           icon: ArrowLeftRight,  roles: ['analyst'] },
  { label: 'Reports',     path: '/reports',            icon: BarChart3,       roles: ['analyst'] },
  // Shared
  { label: 'Profile',     path: '/profile',            icon: User,            roles: ['admin', 'officer', 'analyst'] },
]

interface Props {
  className?: string
}

export default function Sidebar({ className }: Props) {
  const [collapsed, setCollapsed] = useState(false)
  const { user, logout } = useAuth()
  const navigate = useNavigate()

  const roleItems = NAV_ITEMS.filter(item => user && item.roles.includes(user.role))

  async function handleLogout() {
    await logout()
    toast.success('Signed out successfully')
    navigate('/login')
  }

  return (
    <motion.aside
      animate={{ width: collapsed ? 60 : 240 }}
      transition={{ type: 'spring', stiffness: 300, damping: 30 }}
      className={cn(
        'flex flex-col h-full bg-bg-secondary border-r border-border overflow-hidden flex-shrink-0',
        className,
      )}
    >
      {/* Logo area */}
      <div className="flex items-center justify-between p-4 border-b border-border flex-shrink-0">
        <AnimatePresence mode="wait">
          {!collapsed && (
            <motion.div
              key="logo"
              initial={{ opacity: 0, x: -10 }}
              animate={{ opacity: 1, x: 0 }}
              exit={{ opacity: 0, x: -10 }}
              transition={{ duration: 0.15 }}
              className="flex items-center gap-2 min-w-0"
            >
              <div className="w-6 h-6 rounded bg-accent-cyan/10 border border-accent-cyan/30 flex items-center justify-center flex-shrink-0">
                <Shield className="w-3 h-3 text-accent-cyan" />
              </div>
              <span className="font-mono text-sm font-semibold text-accent-cyan tracking-wider truncate">
                PROVENANCE
              </span>
            </motion.div>
          )}
          {collapsed && (
            <motion.div
              key="icon"
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              exit={{ opacity: 0 }}
              className="w-6 h-6 rounded bg-accent-cyan/10 border border-accent-cyan/30 flex items-center justify-center mx-auto"
            >
              <Shield className="w-3 h-3 text-accent-cyan" />
            </motion.div>
          )}
        </AnimatePresence>

        <button
          onClick={() => setCollapsed(c => !c)}
          className="p-1 rounded text-text-muted hover:text-accent-cyan hover:bg-accent-cyan/10 transition-colors flex-shrink-0"
          aria-label={collapsed ? 'Expand sidebar' : 'Collapse sidebar'}
        >
          {collapsed
            ? <ChevronRight className="w-4 h-4" />
            : <ChevronLeft className="w-4 h-4" />
          }
        </button>
      </div>

      {/* Nav items */}
      <nav className="flex-1 overflow-y-auto py-3 space-y-0.5 px-2">
        {roleItems.map(item => (
          <NavLink
            key={item.path + item.label}
            to={item.path}
            className={({ isActive }) =>
              cn(
                'flex items-center gap-3 px-2 py-2 rounded text-sm transition-all duration-150 group relative',
                isActive
                  ? 'bg-accent-cyan/10 text-accent-cyan border-l-2 border-accent-cyan'
                  : 'text-text-muted hover:text-text-primary hover:bg-bg-elevated border-l-2 border-transparent',
              )
            }
            title={collapsed ? item.label : undefined}
          >
            <item.icon className="w-4 h-4 flex-shrink-0" />
            <AnimatePresence mode="wait">
              {!collapsed && (
                <motion.span
                  key="label"
                  initial={{ opacity: 0, width: 0 }}
                  animate={{ opacity: 1, width: 'auto' }}
                  exit={{ opacity: 0, width: 0 }}
                  transition={{ duration: 0.15 }}
                  className="truncate whitespace-nowrap overflow-hidden"
                >
                  {item.label}
                </motion.span>
              )}
            </AnimatePresence>
          </NavLink>
        ))}
      </nav>

      {/* User chip + logout */}
      <div className="border-t border-border p-3 flex-shrink-0">
        {!collapsed ? (
          <div className="space-y-2">
            <div className="flex items-center gap-2 px-2">
              <div className="w-7 h-7 rounded-full bg-accent-cyan/15 border border-accent-cyan/30 flex items-center justify-center flex-shrink-0">
                <span className="font-mono text-xs text-accent-cyan font-semibold">
                  {user?.username.slice(0, 2).toUpperCase()}
                </span>
              </div>
              <div className="flex-1 min-w-0">
                <p className="text-xs text-text-primary truncate font-medium">{user?.username}</p>
                {user && <RoleBadge role={user.role} />}
              </div>
            </div>
            <button
              onClick={handleLogout}
              className="w-full flex items-center gap-2 px-2 py-1.5 rounded text-sm text-text-muted hover:text-critical hover:bg-critical/10 transition-colors"
            >
              <LogOut className="w-4 h-4" />
              <span>Sign out</span>
            </button>
          </div>
        ) : (
          <div className="flex flex-col items-center gap-2">
            <div className="w-7 h-7 rounded-full bg-accent-cyan/15 border border-accent-cyan/30 flex items-center justify-center">
              <span className="font-mono text-xs text-accent-cyan font-semibold">
                {user?.username.slice(0, 2).toUpperCase()}
              </span>
            </div>
            <button
              onClick={handleLogout}
              className="p-1.5 rounded text-text-muted hover:text-critical hover:bg-critical/10 transition-colors"
              aria-label="Sign out"
              title="Sign out"
            >
              <LogOut className="w-3.5 h-3.5" />
            </button>
          </div>
        )}
      </div>
    </motion.aside>
  )
}
