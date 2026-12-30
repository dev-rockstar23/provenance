/**
 * PROVENANCE API layer.
 *
 * VITE_USE_STUB_API=true  → in-memory stub (no backend needed)
 * VITE_USE_STUB_API=false → real FastAPI backend
 */

export * from './types'
export * from './endpoints'

const USE_STUB = import.meta.env.VITE_USE_STUB_API === 'true'

if (USE_STUB) {
  console.log(
    '%c[PROVENANCE] ⚠  STUB API active',
    'color: #F59E0B; font-weight: 600; font-family: JetBrains Mono, monospace;',
  )
  console.log(
    '%c[PROVENANCE] Credentials:\n  Officer → off.verma / password123\n  Analyst → ana.mehta / password123\n  Admin   → mobile 9876543210 → OTP 123456',
    'color: #00D1FF; font-family: JetBrains Mono, monospace; font-size: 11px;',
  )
}

// Static imports — tree-shaken by Vite based on the env var
import * as stubApi from './stub/index'
import * as realApi from './real/index'

export const api = USE_STUB ? stubApi : realApi
