import { useState, useEffect, useCallback } from 'react'
import { useLocation } from 'react-router-dom'
import { Bell, Search, ChevronRight } from 'lucide-react'
import { cn } from '@/lib/utils'
import { RoleBadge } from '@/components/shared/StatusBadge'
import { useAuth } from '@/stores/authStore'
import CommandPalette from '@/components/shared/CommandPalette'

function getBreadcrumb(pathname: string): string[] {
  const map: Record<string, string[]> = {
    '/admin/dashboard': ['Admin', 'Command Centre'],
    '/admin/users':     ['Admin', 'User Management'],
    '/admin/keys':      ['Admin', 'Key Management'],
    '/admin/audit':     ['Admin', 'Audit Trail'],
    '/admin/security':  ['Admin', 'Security Monitoring'],
    '/admin/health':    ['Admin', 'System Health'],
    '/officer/dashboard': ['Officer', 'Dashboard'],
    '/analyst/dashboard': ['Analyst', 'Dashboard'],
    '/cases':              ['Officer', 'Cases'],
    '/evidence/register':  ['Officer', 'Register Evidence'],
    '/evidence':           ['Evidence', 'Registry'],
    '/reports':            ['Analyst', 'Reports'],
    '/profile':            ['Account', 'Profile'],
  }
  if (map[pathname]) return map[pathname]
  if (pathname.startsWith('/evidence/') && pathname.endsWith('/verify'))   return ['Evidence', 'Verification']
  if (pathname.startsWith('/evidence/') && pathname.endsWith('/custody'))  return ['Evidence', 'Chain of Custody']
  if (pathname.startsWith('/evidence/')) return ['Evidence', 'Detail']
  return ['PROVENANCE']
}

export default function TopNav() {
  const location = useLocation()
  const { user } = useAuth()
  const [commandOpen, setCommandOpen] = useState(false)
  const crumbs = getBreadcrumb(location.pathname)

  const handleKeyDown = useCallback((e: KeyboardEvent) => {
    if ((e.metaKey || e.ctrlKey) && e.key === 'k') {
      e.preventDefault()
      setCommandOpen(o => !o)
    }
  }, [])

  useEffect(() => {
    window.addEventListener('keydown', handleKeyDown)
    return () => window.removeEventListener('keydown', handleKeyDown)
  }, [handleKeyDown])

  return (
    <>
      <header className="h-14 border-b border-border bg-bg-secondary flex items-center px-4 gap-4 flex-shrink-0">
        {/* Breadcrumb */}
        <nav aria-label="Breadcrumb" className="flex items-center gap-1 flex-1 min-w-0">
          {crumbs.map((crumb, i) => (
            <span key={i} className="flex items-center gap-1">
              {i > 0 && <ChevronRight className="w-3 h-3 text-text-muted" />}
              <span
                className={cn(
                  'font-mono text-xs tracking-wide',
                  i === crumbs.length - 1
                    ? 'text-text-primary font-medium'
                    : 'text-text-muted',
                )}
              >
                {crumb}
              </span>
            </span>
          ))}
        </nav>

        {/* Right actions */}
        <div className="flex items-center gap-2 flex-shrink-0">
          {/* Command palette trigger */}
          <button
            onClick={() => setCommandOpen(true)}
            className={cn(
              'flex items-center gap-2 px-2.5 py-1.5 rounded text-xs font-mono',
              'text-text-muted border border-border',
              'hover:border-accent-cyan/40 hover:text-accent-cyan transition-colors',
            )}
            aria-label="Open command palette"
          >
            <Search className="w-3 h-3" />
            <span className="hidden sm:inline">Search</span>
            <kbd className="hidden sm:flex items-center gap-0.5 text-[10px] text-text-muted">
              <span>⌘</span><span>K</span>
            </kbd>
          </button>

          {/* Notification bell */}
          <button
            className="relative p-2 rounded text-text-muted hover:text-accent-cyan hover:bg-accent-cyan/10 transition-colors"
            aria-label="Notifications"
          >
            <Bell className="w-4 h-4" />
          </button>

          {/* User chip */}
          {user && (
            <div className="flex items-center gap-2 pl-2 border-l border-border">
              <RoleBadge role={user.role} />
              <span className="text-xs text-text-muted font-mono hidden sm:inline">{user.username}</span>
            </div>
          )}
        </div>
      </header>

      <CommandPalette open={commandOpen} onOpenChange={setCommandOpen} />
    </>
  )
}
