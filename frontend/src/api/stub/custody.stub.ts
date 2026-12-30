import { readSharedStubState, stubDelay, log, writeSharedStubState } from './utils'
import { MOCK_CUSTODY_EVENTS, MOCK_ANALYST, MOCK_OFFICER, MOCK_USERS } from './data'
import type { CustodyAnalyst, CustodyEvent, TransferRequest, RejectTransferRequest, PaginatedResponse } from '../types'
import { ApiError } from '../client'
import { evidenceStub } from './evidence.stub'

export const custodyStub = {
  listAnalysts: async (): Promise<CustodyAnalyst[]> => {
    log('GET', '/custody/analysts')
    await stubDelay()
    return MOCK_USERS
      .filter(user => user.role === 'analyst' && user.is_active)
      .map(({ id, username }) => ({ id, username, role: 'analyst' }))
  },

  getChain: async (evidenceId: string): Promise<CustodyEvent[]> => {
    log('GET', `/custody/${evidenceId}`)
    await stubDelay()
    return readSharedStubState('custody-events', MOCK_CUSTODY_EVENTS).filter(e => e.evidence_id === evidenceId)
  },

  initiateTransfer: async (body: TransferRequest): Promise<CustodyEvent> => {
    log('POST', '/custody/transfer')
    await stubDelay()
    const evidence = await evidenceStub.getById(body.evidence_id)
    if (evidence.current_custodian !== MOCK_OFFICER.id) {
      throw new ApiError(403, 'Only the current custodian may transfer this evidence')
    }
    if (evidence.lifecycle_status !== 'active') {
      throw new ApiError(409, `Evidence is currently '${evidence.lifecycle_status}' — cannot transfer`)
    }
    const analyst = MOCK_USERS.find(user =>
      user.id === body.to_custodian && user.role === 'analyst' && user.is_active,
    )
    if (!analyst) throw new ApiError(404, 'Target analyst not found or inactive')
    const events = readSharedStubState('custody-events', MOCK_CUSTODY_EVENTS)
    const newEvent: CustodyEvent = {
      id: `cst-new-${crypto.randomUUID()}`,
      evidence_id: body.evidence_id,
      from_custodian: MOCK_OFFICER.id,
      to_custodian: body.to_custodian,
      transfer_reason: body.transfer_reason,
      transfer_notes: body.transfer_notes,
      initiated_at: new Date().toISOString(),
      status: 'pending',
      initiated_by: MOCK_OFFICER.id,
      from_custodian_user: MOCK_OFFICER,
      to_custodian_user: analyst,
    }
    writeSharedStubState('custody-events', [...events, newEvent])
    evidenceStub.updateCustody(body.evidence_id, MOCK_OFFICER.id, 'in_transfer')
    return newEvent
  },

  getIncoming: async (): Promise<PaginatedResponse<CustodyEvent>> => {
    log('GET', '/custody/transfers/incoming')
    await stubDelay()
    const events = readSharedStubState('custody-events', MOCK_CUSTODY_EVENTS)
    const incoming = events.filter(e => e.to_custodian === MOCK_ANALYST.id && e.status === 'pending')
    return { items: incoming, total: incoming.length, page: 1, page_size: 20, total_pages: 1 }
  },

  getOutgoing: async (): Promise<PaginatedResponse<CustodyEvent>> => {
    log('GET', '/custody/transfers/outgoing')
    await stubDelay()
    const events = readSharedStubState('custody-events', MOCK_CUSTODY_EVENTS)
    const outgoing = events.filter(e => e.from_custodian === MOCK_OFFICER.id)
    return { items: outgoing, total: outgoing.length, page: 1, page_size: 20, total_pages: 1 }
  },

  accept: async (id: string): Promise<CustodyEvent> => {
    log('PUT', `/custody/transfers/${id}/accept`)
    await stubDelay()
    const events = readSharedStubState('custody-events', MOCK_CUSTODY_EVENTS)
    const idx = events.findIndex(e => e.id === id)
    if (idx === -1) throw new ApiError(404, 'Transfer event not found')
    const updatedEvents = [...events]
    updatedEvents[idx] = { ...events[idx], status: 'accepted', accepted_at: new Date().toISOString() }
    writeSharedStubState('custody-events', updatedEvents)
    evidenceStub.updateCustody(updatedEvents[idx].evidence_id, updatedEvents[idx].to_custodian, 'active')
    return updatedEvents[idx]
  },

  reject: async (id: string, body: RejectTransferRequest): Promise<CustodyEvent> => {
    log('PUT', `/custody/transfers/${id}/reject`)
    await stubDelay()
    const events = readSharedStubState('custody-events', MOCK_CUSTODY_EVENTS)
    const idx = events.findIndex(e => e.id === id)
    if (idx === -1) throw new ApiError(404, 'Transfer event not found')
    const updatedEvents = [...events]
    updatedEvents[idx] = { ...events[idx], status: 'rejected', accepted_at: new Date().toISOString(), transfer_notes: body.reason }
    writeSharedStubState('custody-events', updatedEvents)
    evidenceStub.updateCustody(updatedEvents[idx].evidence_id, updatedEvents[idx].from_custodian, 'active')
    return updatedEvents[idx]
  },
}
