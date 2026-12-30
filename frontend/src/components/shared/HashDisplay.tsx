import { useState } from 'react'
import { Copy, Check, AlertTriangle } from 'lucide-react'
import { cn } from '@/lib/utils'
import { copyToClipboard } from '@/lib/utils'
import type { IntegrityStatus } from '@/api/types'

interface Props {
  hash: string
  status?: IntegrityStatus
  truncate?: boolean
  label?: string
  className?: string
}

export default function HashDisplay({ hash, status, truncate = false, label, className }: Props) {
  const [copied, setCopied] = useState(false)

  const isCompromised = status === 'compromised'
  const displayHash = truncate ? hash.slice(0, 16) + '...' + hash.slice(-8) : hash

  async function handleCopy() {
    await copyToClipboard(hash)
    setCopied(true)
    setTimeout(() => setCopied(false), 2000)
  }

  return (
    <div className={cn('space-y-1', className)}>
      {label && (
        <p className="text-[10px] font-mono tracking-widest text-text-muted uppercase">{label}</p>
      )}
      <div
        className={cn(
          'flex items-center gap-2 px-3 py-2 rounded font-mono text-xs',
          'bg-bg-primary border',
          isCompromised
            ? 'border-critical/40 bg-critical/5'
            : 'border-border',
        )}
        role="text"
        aria-label={`SHA-256 hash: ${hash}`}
      >
        {isCompromised && (
          <AlertTriangle className="w-3 h-3 text-critical flex-shrink-0" aria-hidden="true" />
        )}
        <span
          className={cn(
            'flex-1 break-all leading-relaxed tracking-wider',
            isCompromised ? 'text-critical' : 'text-text-code',
          )}
        >
          {displayHash}
        </span>
        <button
          onClick={handleCopy}
          className={cn(
            'flex-shrink-0 p-1 rounded transition-colors',
            'text-text-muted hover:text-accent-cyan focus-visible:outline-accent-cyan',
          )}
          aria-label="Copy hash to clipboard"
          title="Copy SHA-256 hash"
        >
          {copied ? (
            <Check className="w-3 h-3 text-verified" />
          ) : (
            <Copy className="w-3 h-3" />
          )}
        </button>
      </div>
    </div>
  )
}
