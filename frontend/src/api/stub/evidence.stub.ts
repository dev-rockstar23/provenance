import {
  readSharedEvidenceFile,
  readSharedStubState,
  saveSharedEvidenceFile,
  stubDelay,
  log,
  writeSharedStubState,
} from './utils'
import { MOCK_EVIDENCE, MOCK_INTEGRITY_CHECKS, MOCK_OFFICER, MOCK_USERS } from './data'
import { casesStub } from './cases.stub'
import type {
  Evidence, IntegrityCheck, EvidenceFolder, PaginatedResponse,
  EvidenceListParams, VerifyEvidenceResponse,
} from '../types'
import { ApiError } from '../client'

export const evidenceStub = {
  list: async (params?: EvidenceListParams): Promise<PaginatedResponse<Evidence>> => {
    log('GET', '/evidence')
    await stubDelay()
    let items = [...readSharedStubState('evidence', MOCK_EVIDENCE)]
      .sort((a, b) => Date.parse(b.registered_at) - Date.parse(a.registered_at))
    if (params?.search) {
      const q = params.search.toLowerCase()
      items = items.filter(e =>
        e.original_filename.toLowerCase().includes(q) ||
        e.sha256_hash.toLowerCase().includes(q) ||
        e.evidence_uid.toLowerCase().includes(q),
      )
    }
    if (params?.integrity_status) items = items.filter(e => e.integrity_status === params.integrity_status)
    if (params?.lifecycle_status) items = items.filter(e => e.lifecycle_status === params.lifecycle_status)
    if (params?.case_id) items = items.filter(e => e.case_id === params.case_id)
    const total = items.length
    const page = params?.page ?? 1
    const pageSize = params?.page_size ?? 10
    const start = (page - 1) * pageSize
    return {
      items: items.slice(start, start + pageSize),
      total,
      page,
      page_size: pageSize,
      total_pages: Math.ceil(total / pageSize),
    }
  },

  register: async (formData: FormData): Promise<Evidence> => {
    log('POST', '/evidence (multipart)')
    await stubDelay(1500, 2500) // simulate upload + hashing
    const file = formData.get('file') as File | null
    if (!file) throw new ApiError(400, 'Evidence file is required')
    const sha256Hash = await crypto.subtle.digest('SHA-256', await file.arrayBuffer())
    const hash = Array.from(new Uint8Array(sha256Hash), byte => byte.toString(16).padStart(2, '0')).join('')
    const caseId = (formData.get('case_id') as string) ?? ''
    const folderId = (formData.get('folder_id') as string) ?? undefined
    const category = (formData.get('category') as string) ?? 'Document'
    const description = (formData.get('description') as string) ?? ''
    const collectionDate = (formData.get('collection_date') as string) ?? new Date().toISOString().split('T')[0]
    const collectionLocation = (formData.get('collection_location') as string) ?? ''
    const newEvidence: Evidence = {
      id: `evi-new-${crypto.randomUUID()}`,
      evidence_uid: crypto.randomUUID(),
      case_id: caseId,
      folder_id: folderId,
      original_filename: file?.name ?? 'uploaded_file.bin',
      file_size: file?.size ?? Math.floor(Math.random() * 1024 * 1024),
      mime_type: file?.type ?? 'application/octet-stream',
      sha256_hash: hash,
      description,
      category,
      collection_date: collectionDate,
      collection_location: collectionLocation,
      registered_by: MOCK_OFFICER.id,
      current_custodian: MOCK_OFFICER.id,
      integrity_status: 'verified',
      lifecycle_status: 'active',
      registered_at: new Date().toISOString(),
      registered_by_user: MOCK_OFFICER,
      current_custodian_user: MOCK_OFFICER,
    }
    await saveSharedEvidenceFile(newEvidence.id, file)
    const evidence = readSharedStubState('evidence', MOCK_EVIDENCE)
    writeSharedStubState('evidence', [...evidence, newEvidence])
    return newEvidence
  },

  getById: async (id: string): Promise<Evidence> => {
    log('GET', `/evidence/${id}`)
    await stubDelay()
    const ev = readSharedStubState('evidence', MOCK_EVIDENCE).find(e => e.id === id)
    if (!ev) throw new ApiError(404, 'Evidence not found')
    return ev
  },

  verify: async (id: string): Promise<VerifyEvidenceResponse> => {
    log('POST', `/evidence/${id}/verify`)
    await stubDelay(2000, 4000) // longer delay to simulate computation
    const ev = readSharedStubState('evidence', MOCK_EVIDENCE).find(e => e.id === id)
    if (!ev) throw new ApiError(404, 'Evidence not found')
    // For demonstration: compromised evidence fails, everything else passes
    const passes = ev.integrity_status !== 'compromised'
    const computedHash = passes ? ev.sha256_hash : '0'.repeat(64)
    const checkId = `int-new-${Date.now()}`
    const checks = readSharedStubState('integrity-checks', MOCK_INTEGRITY_CHECKS)
    writeSharedStubState('integrity-checks', [...checks, {
      id: checkId,
      evidence_id: id,
      performed_by: MOCK_OFFICER.id,
      performed_at: new Date().toISOString(),
      calculated_hash: computedHash,
      baseline_hash: ev.sha256_hash,
      result: passes ? 'pass' : 'fail',
      performed_by_user: MOCK_OFFICER,
    }])
    return {
      result: passes ? 'pass' : 'fail',
      computed_hash: computedHash,
      baseline_hash: ev.sha256_hash,
      integrity_check_id: checkId,
      matches: passes,
    }
  },

  getVerifications: async (id: string): Promise<IntegrityCheck[]> => {
    log('GET', `/evidence/${id}/verifications`)
    await stubDelay()
    return readSharedStubState('integrity-checks', MOCK_INTEGRITY_CHECKS).filter(c => c.evidence_id === id)
  },

  getFolders: async (caseId: string): Promise<EvidenceFolder[]> => {
    return casesStub.getFolders(caseId)
  },

  updateCustody: (id: string, custodian: string, lifecycle: Evidence['lifecycle_status']): void => {
    const evidenceList = readSharedStubState('evidence', MOCK_EVIDENCE)
    const idx = evidenceList.findIndex(e => e.id === id)
    if (idx === -1) throw new ApiError(404, 'Evidence not found')
    const updatedEvidence = [...evidenceList]
    updatedEvidence[idx] = {
      ...evidenceList[idx],
      current_custodian: custodian,
      current_custodian_user: MOCK_USERS.find(user => user.id === custodian),
      lifecycle_status: lifecycle,
    }
    writeSharedStubState('evidence', updatedEvidence)
  },

  download: async (id: string): Promise<Blob> => {
    log('GET', `/evidence/${id}/download`)
    await stubDelay()
    const ev = readSharedStubState('evidence', MOCK_EVIDENCE).find(e => e.id === id)
    if (!ev) throw new ApiError(404, 'Evidence not found')
    return readSharedEvidenceFile(id)
  },

  saveExamination: async (id: string, body: { notes: string }): Promise<void> => {
    log('POST', `/evidence/${id}/examinations`)
    await stubDelay()
    console.log(`[STUB] Examination notes saved for evidence ${id}:`, body.notes)
  },
}
