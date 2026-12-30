import { stubDelay, log } from './utils'
import { MOCK_AUDIT_LOGS, MOCK_SECURITY_EVENTS } from './data'
import type { AuditLog, SecurityEvent, PaginatedResponse, AuditChainVerifyResponse, AuditLogParams, SecurityEventParams } from '../types'

export const auditStub = {
  listLogs: async (params?: AuditLogParams): Promise<PaginatedResponse<AuditLog>> => {
    log('GET', '/audit/logs')
    await stubDelay()
    let items = [...MOCK_AUDIT_LOGS].reverse()
    if (params?.event_type) items = items.filter(l => l.event_type === params.event_type)
    if (params?.result) items = items.filter(l => l.result === params.result)
    const total = items.length
    const page = params?.page ?? 1
    const pageSize = params?.page_size ?? 20
    const start = (page - 1) * pageSize
    return { items: items.slice(start, start + pageSize), total, page, page_size: pageSize, total_pages: Math.ceil(total / pageSize) }
  },

  getLog: async (eventId: string): Promise<AuditLog> => {
    log('GET', `/audit/logs/${eventId}`)
    await stubDelay()
    const entry = MOCK_AUDIT_LOGS.find(l => l.event_id === eventId)
    if (!entry) throw new Error('Audit log entry not found')
    return entry
  },

  verifyChain: async (): Promise<AuditChainVerifyResponse> => {
    log('POST', '/audit/verify-chain')
    await stubDelay(1500, 2500) // simulate re-walking all entries
    return { valid: true, entries_verified: MOCK_AUDIT_LOGS.length }
  },

  getRecentLogins: async (): Promise<AuditLog[]> => {
    log('GET', '/audit/logs?event_type=AUTH_LOGIN_SUCCESS')
    await stubDelay()
    return MOCK_AUDIT_LOGS.filter(l =>
      l.event_type === 'AUTH_LOGIN_SUCCESS' || l.event_type === 'AUTH_LOGIN_FAILURE'
    ).slice(0, 10)
  },

  listSecurityEvents: async (params?: SecurityEventParams): Promise<PaginatedResponse<SecurityEvent>> => {
    log('GET', '/security/events')
    await stubDelay()
    let items = [...MOCK_SECURITY_EVENTS]
    if (params?.severity) items = items.filter(e => e.severity === params.severity)
    if (params?.event_type) items = items.filter(e => e.event_type === params.event_type)
    return { items, total: items.length, page: 1, page_size: 20, total_pages: 1 }
  },
}
