import { Component, type ReactNode, type ErrorInfo } from 'react'
import { AlertTriangle } from 'lucide-react'
import { Button } from '@/components/ui/button'

interface Props { children: ReactNode; fallback?: ReactNode }
interface State { error: Error | null }

export class ErrorBoundary extends Component<Props, State> {
  state: State = { error: null }

  static getDerivedStateFromError(error: Error): State {
    return { error }
  }

  componentDidCatch(error: Error, info: ErrorInfo) {
    console.error('[PROVENANCE] Unhandled error:', error, info)
  }

  render() {
    if (this.state.error) {
      if (this.props.fallback) return this.props.fallback
      return (
        <div className="min-h-screen bg-bg-primary flex items-center justify-center p-6">
          <div className="max-w-md w-full panel p-8 text-center space-y-4">
            <AlertTriangle className="w-12 h-12 text-critical mx-auto" />
            <div>
              <p className="font-mono text-critical text-lg tracking-wider">SYSTEM ERROR</p>
              <p className="text-text-muted text-sm mt-2">
                An unexpected error occurred. Please refresh the page.
              </p>
              <p className="text-text-muted/50 font-mono text-xs mt-1">
                {this.state.error.message}
              </p>
            </div>
            <Button
              variant="outline"
              className="border-accent-cyan/30 text-accent-cyan hover:bg-accent-cyan/10"
              onClick={() => window.location.reload()}
            >
              Reload Application
            </Button>
          </div>
        </div>
      )
    }
    return this.props.children
  }
}
