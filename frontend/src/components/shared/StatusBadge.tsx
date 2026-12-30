import { cn } from '@/lib/utils'
import type { IntegrityStatus, LifecycleStatus, CustodyStatus, KeyStatus, CaseStatus, Severity, UserRole } from '@/api/types'

type BadgeVariant = 'verified' | 'compromised' | 'unchecked' | 'active' | 'in_transfer' |
  'retired' | 'pending' | 'accepted' | 'rejected' | 'assigned' | 'revoked' |
  'open' | 'closed' | 'archived' | 'admin' | 'officer' | 'analyst' |
  'INFO' | 'LOW' | 'MEDIUM' | 'HIGH' | 'CRITICAL' | 'operational' | 'degraded' | 'down'

const VARIANT_STYLES: Record<BadgeVariant, string> = {
  verified:     'bg-verified/15 text-verified border border-verified/30',
  compromised:  'bg-critical/15 text-critical border border-critical/30',
  unchecked:    'bg-text-muted/15 text-text-muted border border-text-muted/20',
  active:       'bg-verified/15 text-verified border border-verified/30',
  in_transfer:  'bg-warning/15 text-warning border border-warning/30',
  retired:      'bg-text-muted/15 text-text-muted border border-text-muted/20',
  pending:      'bg-warning/15 text-warning border border-warning/30',
  accepted:     'bg-verified/15 text-verified border border-verified/30',
  rejected:     'bg-critical/15 text-critical border border-critical/30',
  assigned:     'bg-accent-blue/15 text-accent-blue border border-accent-blue/30',
  revoked:      'bg-warning/15 text-warning border border-warning/30',
  open:         'bg-accent-cyan/15 text-accent-cyan border border-accent-cyan/30',
  closed:       'bg-text-muted/15 text-text-muted border border-text-muted/20',
  archived:     'bg-text-muted/10 text-text-muted border border-text-muted/15',
  admin:        'bg-accent-violet/15 text-accent-violet border border-accent-violet/30',
  officer:      'bg-accent-blue/15 text-accent-blue border border-accent-blue/30',
  analyst:      'bg-accent-cyan/15 text-accent-cyan border border-accent-cyan/30',
  INFO:         'bg-info/15 text-info border border-info/30',
  LOW:          'bg-info/15 text-info border border-info/30',
  MEDIUM:       'bg-warning/15 text-warning border border-warning/30',
  HIGH:         'bg-critical/15 text-critical border border-critical/30',
  CRITICAL:     'bg-critical/20 text-critical border border-critical/40 animate-pulse',
  operational:  'bg-verified/15 text-verified border border-verified/30',
  degraded:     'bg-warning/15 text-warning border border-warning/30',
  down:         'bg-critical/15 text-critical border border-critical/30',
}

const LABELS: Partial<Record<BadgeVariant, string>> = {
  verified:    'VERIFIED',
  compromised: 'COMPROMISED',
  unchecked:   'UNCHECKED',
  in_transfer: 'IN TRANSFER',
  admin:       'ADMIN',
  officer:     'OFFICER',
  analyst:     'ANALYST',
  operational: 'OPERATIONAL',
  degraded:    'DEGRADED',
  down:        'DOWN',
}

interface Props {
  variant: BadgeVariant
  label?: string
  className?: string
  dot?: boolean
}

export default function StatusBadge({ variant, label, className, dot = true }: Props) {
  const styles = VARIANT_STYLES[variant] ?? VARIANT_STYLES.unchecked
  const displayLabel = label ?? LABELS[variant] ?? variant.toUpperCase().replace('_', ' ')

  return (
    <span
      className={cn(
        'inline-flex items-center gap-1.5 px-2 py-0.5 rounded text-[10px] font-mono font-medium tracking-wider uppercase',
        styles,
        className,
      )}
    >
      {dot && (
        <span className="w-1.5 h-1.5 rounded-full bg-current opacity-80 flex-shrink-0" />
      )}
      {displayLabel}
    </span>
  )
}

// Convenience wrappers
export function IntegrityBadge({ status }: { status: IntegrityStatus }) {
  return <StatusBadge variant={status} />
}
export function LifecycleBadge({ status }: { status: LifecycleStatus }) {
  return <StatusBadge variant={status} />
}
export function CustodyBadge({ status }: { status: CustodyStatus }) {
  return <StatusBadge variant={status} />
}
export function KeyBadge({ status }: { status: KeyStatus }) {
  return <StatusBadge variant={status} />
}
export function CaseBadge({ status }: { status: CaseStatus }) {
  return <StatusBadge variant={status} />
}
export function SeverityBadge({ severity }: { severity: Severity }) {
  return <StatusBadge variant={severity} />
}
export function RoleBadge({ role }: { role: UserRole }) {
  return <StatusBadge variant={role} />
}
