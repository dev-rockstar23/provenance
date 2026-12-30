import { stubDelay, log } from './utils'
import { MOCK_SYSTEM_HEALTH } from './data'
import type { SystemHealthResponse } from '../types'

export const systemStub = {
  getHealth: async (): Promise<SystemHealthResponse> => {
    log('GET', '/system/health')
    await stubDelay(100, 300)
    return { ...MOCK_SYSTEM_HEALTH, timestamp: new Date().toISOString() }
  },
}
