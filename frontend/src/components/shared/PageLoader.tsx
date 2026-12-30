export default function PageLoader() {
  return (
    <div className="fixed inset-0 bg-bg-primary flex items-center justify-center z-50">
      <div className="flex flex-col items-center gap-4">
        {/* Animated PROVENANCE wordmark */}
        <div className="text-accent-cyan font-mono text-xl font-semibold tracking-[0.3em] animate-pulse">
          PROVENANCE
        </div>
        {/* Scan line loader */}
        <div className="w-48 h-px bg-bg-elevated overflow-hidden relative">
          <div className="absolute inset-y-0 w-16 bg-gradient-to-r from-transparent via-accent-cyan to-transparent animate-[scan_1.5s_ease-in-out_infinite]" />
        </div>
        <p className="text-text-muted font-mono text-xs tracking-widest">INITIALISING SYSTEM...</p>
      </div>
    </div>
  )
}
