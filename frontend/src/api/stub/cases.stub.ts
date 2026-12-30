import { readSharedStubState, stubDelay, log, writeSharedStubState } from './utils'
import { MOCK_CASES, MOCK_OFFICER } from './data'
import type { Case, PaginatedResponse, CreateCaseRequest, EvidenceFolder, CreateFolderRequest } from '../types'
import { ApiError } from '../client'

const INITIAL_FOLDERS: EvidenceFolder[] = MOCK_CASES.flatMap(c => [
  {
    id: `${c.id}-devices`,
    case_id: c.id,
    folder_name: 'Digital Devices',
    created_by: MOCK_OFFICER.id,
    created_at: '2026-12-01T09:00:00Z',
  },
  {
    id: `${c.id}-network`,
    case_id: c.id,
    folder_name: 'Network Evidence',
    created_by: MOCK_OFFICER.id,
    created_at: '2026-12-01T09:05:00Z',
  },
])

export const casesStub = {
  list: async (): Promise<PaginatedResponse<Case>> => {
    log('GET', '/cases')
    await stubDelay()
    const cases = readSharedStubState('cases', MOCK_CASES)
    return { items: cases, total: cases.length, page: 1, page_size: 20, total_pages: 1 }
  },

  create: async (body: CreateCaseRequest): Promise<Case> => {
    log('POST', '/cases')
    await stubDelay()
    const cases = readSharedStubState('cases', MOCK_CASES)
    if (cases.find(c => c.case_reference === body.case_reference)) {
      throw new ApiError(409, 'Case reference already exists')
    }
    const newCase: Case = {
      id: `cas-new-${crypto.randomUUID()}`,
      case_reference: body.case_reference,
      title: body.title,
      description: body.description,
      category: body.category,
      status: 'open',
      created_by: MOCK_OFFICER.id,
      created_at: new Date().toISOString(),
      updated_at: new Date().toISOString(),
      evidence_count: 0,
      created_by_user: MOCK_OFFICER,
    }
    writeSharedStubState('cases', [...cases, newCase])
    return newCase
  },

  getById: async (id: string): Promise<Case> => {
    log('GET', `/cases/${id}`)
    await stubDelay()
    const c = readSharedStubState('cases', MOCK_CASES).find(c => c.id === id)
    if (!c) throw new ApiError(404, 'Case not found')
    return c
  },

  updateStatus: async (id: string, status: Case['status']): Promise<Case> => {
    log('PATCH', `/cases/${id}/status`)
    await stubDelay()
    const cases = readSharedStubState('cases', MOCK_CASES)
    const idx = cases.findIndex(c => c.id === id)
    if (idx === -1) throw new ApiError(404, 'Case not found')
    const updatedCases = [...cases]
    updatedCases[idx] = { ...cases[idx], status, updated_at: new Date().toISOString() }
    writeSharedStubState('cases', updatedCases)
    return updatedCases[idx]
  },

  getFolders: async (id: string): Promise<EvidenceFolder[]> => {
    log('GET', `/cases/${id}/folders`)
    await stubDelay()
    return readSharedStubState('folders', INITIAL_FOLDERS).filter(folder => folder.case_id === id)
  },

  createFolder: async (id: string, body: CreateFolderRequest): Promise<EvidenceFolder> => {
    log('POST', `/cases/${id}/folders`)
    await stubDelay()
    const folders = readSharedStubState('folders', INITIAL_FOLDERS)
    const folder: EvidenceFolder = {
      id: `fld-new-${crypto.randomUUID()}`,
      case_id: id,
      folder_name: body.folder_name,
      created_by: MOCK_OFFICER.id,
      created_at: new Date().toISOString(),
    }
    writeSharedStubState('folders', [...folders, folder])
    return folder
  },
}
