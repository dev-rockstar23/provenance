/**
 * Real API client — wires every domain module to the actual FastAPI backend.
 * Swap VITE_USE_STUB_API=false to activate.
 */

import { apiClient, BASE_URL } from '../client'
import { API } from '../endpoints'
import type {
  LoginRequest, AdminOTPRequest, AdminOTPVerify,
  CreateUserRequest, UpdateUserRequest, ResetPasswordRequest,
  CreateCaseRequest, UpdateCaseStatusRequest, CreateFolderRequest,
  RegisterEvidenceRequest, SaveExaminationRequest,
  TransferRequest, RejectTransferRequest,
  CreateKeyRequest, AssignKeyRequest,
  GenerateReportRequest,
  PaginatedResponse, AuditLogParams, EvidenceListParams, SecurityEventParams,
  User, Case, Evidence, CustodyEvent, CustodyAnalyst, IntegrityCheck, KeyRecord, AuditLog,
  Report, SecurityEvent, EvidenceFolder,
  LoginResponse, AuthMeResponse, VerifyEvidenceResponse,
  AuditChainVerifyResponse, DashboardStats, OfficerDashboardStats,
  AnalystDashboardStats, SystemHealthResponse,
} from '../types'

// ─── Auth ─────────────────────────────────────────────────────────────────────
export const auth = {
  login: (body: LoginRequest) => apiClient.post<LoginResponse>(API.AUTH.LOGIN, body),
  adminOTPRequest: (body: AdminOTPRequest) => apiClient.post<{ message: string }>(API.AUTH.ADMIN_OTP_REQUEST, body),
  adminOTPVerify: (body: AdminOTPVerify) => apiClient.post<LoginResponse>(API.AUTH.ADMIN_OTP_VERIFY, body),
  logout: () => apiClient.post<void>(API.AUTH.LOGOUT),
  me: () => apiClient.get<AuthMeResponse>(API.AUTH.ME),
}

// ─── Admin ────────────────────────────────────────────────────────────────────
export const admin = {
  getDashboardStats: () => apiClient.get<DashboardStats>(API.ADMIN.DASHBOARD_STATS),
  listUsers: (params?: Record<string, string | number>) => {
    const filtered: Record<string, string> = {}
    if (params) {
      for (const [k, v] of Object.entries(params)) {
        if (v !== undefined && v !== null && v !== '') filtered[k] = String(v)
      }
    }
    const qs = Object.keys(filtered).length ? '?' + new URLSearchParams(filtered).toString() : ''
    return apiClient.get<PaginatedResponse<User>>(API.ADMIN.USERS(qs))
  },
  createUser: (body: CreateUserRequest) => apiClient.post<User>(API.ADMIN.USERS(), body),
  updateUser: (id: string, body: UpdateUserRequest) => apiClient.put<User>(API.ADMIN.USER(id), body),
  activateUser: (id: string) => apiClient.patch<User>(API.ADMIN.USER_ACTIVATE(id)),
  deactivateUser: (id: string) => apiClient.patch<User>(API.ADMIN.USER_DEACTIVATE(id)),
  unlockUser: (id: string) => apiClient.patch<User>(API.ADMIN.USER_UNLOCK(id)),
  resetPassword: (id: string, body: ResetPasswordRequest) => apiClient.patch<User>(API.ADMIN.USER_RESET_PASSWORD(id), body),
  listKeys: () => apiClient.get<PaginatedResponse<KeyRecord>>(API.ADMIN.KEYS),
  createKey: (body: CreateKeyRequest) => apiClient.post<KeyRecord>(API.ADMIN.KEYS, body),
  assignKey: (uid: string, body: AssignKeyRequest) => apiClient.post<KeyRecord>(API.ADMIN.KEY_ASSIGN(uid), body),
  rotateKey: (uid: string) => apiClient.post<KeyRecord>(API.ADMIN.KEY_ROTATE(uid)),
  revokeKey: (uid: string) => apiClient.post<KeyRecord>(API.ADMIN.KEY_REVOKE(uid)),
  retireKey: (uid: string) => apiClient.post<KeyRecord>(API.ADMIN.KEY_RETIRE(uid)),
}

// ─── Cases ────────────────────────────────────────────────────────────────────
export const cases = {
  list: () => apiClient.get<PaginatedResponse<Case>>(API.CASES.LIST),
  create: (body: CreateCaseRequest) => apiClient.post<Case>(API.CASES.CREATE, body),
  getById: (id: string) => apiClient.get<Case>(API.CASES.DETAIL(id)),
  updateStatus: (id: string, body: UpdateCaseStatusRequest) => apiClient.patch<Case>(API.CASES.STATUS(id), body),
  getFolders: (id: string) => apiClient.get<EvidenceFolder[]>(API.CASES.FOLDERS(id)),
  createFolder: (id: string, body: CreateFolderRequest) => apiClient.post<EvidenceFolder>(API.CASES.FOLDERS(id), body),
}

// ─── Evidence ─────────────────────────────────────────────────────────────────
export const evidence = {
  list: (params?: EvidenceListParams) => {
    const filtered: Record<string, string> = {}
    if (params) {
      for (const [k, v] of Object.entries(params)) {
        if (v !== undefined && v !== null && v !== '') {
          filtered[k] = String(v)
        }
      }
    }
    const qs = Object.keys(filtered).length ? '?' + new URLSearchParams(filtered).toString() : ''
    return apiClient.get<PaginatedResponse<Evidence>>(`${API.EVIDENCE.LIST}${qs}`)
  },
  // register() accepts a FormData with 'file' + metadata fields
  register: (formData: FormData) => apiClient.postForm<Evidence>(API.EVIDENCE.REGISTER, formData),
  getById: (id: string) => apiClient.get<Evidence>(API.EVIDENCE.DETAIL(id)),
  download: (id: string): string => `${BASE_URL}${API.EVIDENCE.DOWNLOAD(id)}`,
  verify: (id: string) => apiClient.post<VerifyEvidenceResponse>(API.EVIDENCE.VERIFY(id)),
  getVerifications: (id: string) => apiClient.get<IntegrityCheck[]>(API.EVIDENCE.VERIFICATIONS(id)),
  saveExamination: (id: string, body: SaveExaminationRequest) => apiClient.post<void>(API.EVIDENCE.EXAMINATIONS(id), body),
  getFolders: (caseId: string) => apiClient.get<EvidenceFolder[]>(API.CASES.FOLDERS(caseId)),
}

// ─── Custody ──────────────────────────────────────────────────────────────────
export const custody = {
  listAnalysts: () => apiClient.get<CustodyAnalyst[]>(API.CUSTODY.ANALYSTS),
  getChain: (evidenceId: string) => apiClient.get<CustodyEvent[]>(API.CUSTODY.CHAIN(evidenceId)),
  initiateTransfer: (body: TransferRequest) => apiClient.post<CustodyEvent>(API.CUSTODY.TRANSFER, body),
  getIncoming: () => apiClient.get<PaginatedResponse<CustodyEvent>>(API.CUSTODY.INCOMING),
  getOutgoing: () => apiClient.get<PaginatedResponse<CustodyEvent>>(API.CUSTODY.OUTGOING),
  accept: (id: string) => apiClient.put<CustodyEvent>(API.CUSTODY.ACCEPT(id)),
  reject: (id: string, body: RejectTransferRequest) => apiClient.put<CustodyEvent>(API.CUSTODY.REJECT(id), body),
}

// ─── Audit ────────────────────────────────────────────────────────────────────
export const audit = {
  listLogs: (params?: AuditLogParams) => {
    const filtered: Record<string, string> = {}
    if (params) {
      for (const [k, v] of Object.entries(params)) {
        if (v !== undefined && v !== null && v !== '') filtered[k] = String(v)
      }
    }
    const qs = Object.keys(filtered).length ? '?' + new URLSearchParams(filtered).toString() : ''
    return apiClient.get<PaginatedResponse<AuditLog>>(`${API.AUDIT.LOGS}${qs}`)
  },
  getLog: (eventId: string) => apiClient.get<AuditLog>(API.AUDIT.LOG(eventId)),
  verifyChain: () => apiClient.post<AuditChainVerifyResponse>(API.AUDIT.VERIFY_CHAIN),
  getRecentLogins: () => apiClient.get<AuditLog[]>(`${API.AUDIT.LOGS}?event_type=AUTH_LOGIN&limit=10`),
  listSecurityEvents: (params?: SecurityEventParams) => {
    const filtered: Record<string, string> = {}
    if (params) {
      for (const [k, v] of Object.entries(params)) {
        if (v !== undefined && v !== null && v !== '') filtered[k] = String(v)
      }
    }
    const qs = Object.keys(filtered).length ? '?' + new URLSearchParams(filtered).toString() : ''
    return apiClient.get<PaginatedResponse<SecurityEvent>>(`${API.SECURITY.EVENTS}${qs}`)
  },
}

// ─── Reports ──────────────────────────────────────────────────────────────────
export const reports = {
  list: () => apiClient.get<PaginatedResponse<Report>>(API.REPORTS.LIST),
  generate: (body: GenerateReportRequest) => apiClient.post<Report>(API.REPORTS.CREATE, body),
  getById: (uid: string) => apiClient.get<Report>(API.REPORTS.DETAIL(uid)),
  download: (uid: string): string => `${import.meta.env.VITE_API_BASE_URL ?? '/api/v1'}${API.REPORTS.DOWNLOAD(uid)}`,
}

// ─── System ───────────────────────────────────────────────────────────────────
export const system = {
  getHealth: () => apiClient.get<SystemHealthResponse>(API.SYSTEM.HEALTH),
}

// Officer/Analyst dashboard stats
export const dashboard = {
  officer: () => apiClient.get<OfficerDashboardStats>('/officer/dashboard/stats'),
  analyst: () => apiClient.get<AnalystDashboardStats>('/analyst/dashboard/stats'),
}
