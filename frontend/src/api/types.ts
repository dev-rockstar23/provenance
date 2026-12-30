// ─── Enums / Literals ─────────────────────────────────────────────────────────

export type UserRole = 'admin' | 'officer' | 'analyst'
export type IntegrityStatus = 'verified' | 'compromised' | 'unchecked'
export type LifecycleStatus = 'active' | 'in_transfer' | 'retired'
export type CustodyStatus = 'pending' | 'accepted' | 'rejected'
export type KeyStatus = 'active' | 'assigned' | 'revoked' | 'retired'
export type CaseStatus = 'open' | 'closed' | 'archived'
export type VerificationResult = 'pass' | 'fail' | 'error'
export type AuditResult = 'success' | 'failure'
export type Severity = 'INFO' | 'LOW' | 'MEDIUM' | 'HIGH' | 'CRITICAL'
export type ServiceStatus = 'operational' | 'degraded' | 'down'
export type ReportType = 'case_summary' | 'forensic' | 'chain_of_custody' | 'examination'

// ─── Domain Entities ──────────────────────────────────────────────────────────

export interface User {
  id: string
  username: string
  email: string
  mobile_number?: string
  role: UserRole
  is_active: boolean
  created_at: string
  last_login_ip?: string
  last_login_at?: string
  failed_login_attempts: number
  locked_until?: string
}

export interface Case {
  id: string
  case_reference: string
  title: string
  description?: string
  category: string
  status: CaseStatus
  created_by: string
  created_at: string
  updated_at: string
  evidence_count?: number
  created_by_user?: User
}

export interface EvidenceFolder {
  id: string
  case_id: string
  folder_name: string
  created_by: string
  created_at: string
}

export interface Evidence {
  id: string
  evidence_uid: string
  case_id: string
  folder_id?: string
  original_filename: string
  file_size: number
  mime_type: string
  sha256_hash: string
  description?: string
  category: string
  collection_date: string
  collection_location?: string
  registered_by: string
  current_custodian: string
  integrity_status: IntegrityStatus
  lifecycle_status: LifecycleStatus
  registered_at: string
  case?: Case
  registered_by_user?: User
  current_custodian_user?: User
  folder?: EvidenceFolder
}

export interface CustodyEvent {
  id: string
  evidence_id: string
  from_custodian: string
  to_custodian: string
  transfer_reason: string
  transfer_notes?: string
  initiated_at: string
  accepted_at?: string
  status: CustodyStatus
  initiated_by: string
  from_custodian_user?: User
  to_custodian_user?: User
}

export interface CustodyAnalyst {
  id: string
  username: string
  role: 'analyst'
}

export interface IntegrityCheck {
  id: string
  evidence_id: string
  performed_by: string
  performed_at: string
  calculated_hash: string
  baseline_hash: string
  result: VerificationResult
  error_message?: string
  performed_by_user?: User
}

export interface KeyRecord {
  id: string
  key_uid: string
  label: string
  scope: string
  version: number
  status: KeyStatus
  assigned_officer?: string
  assigned_analyst?: string
  created_by: string
  created_at: string
  rotated_at?: string
  revoked_at?: string
  retired_at?: string
  assigned_officer_user?: User
  assigned_analyst_user?: User
  created_by_user?: User
}

export interface AuditLog {
  id: number
  event_id: string
  actor_id: string
  event_type: string
  target_resource: string
  target_id?: string
  metadata_json?: Record<string, unknown>
  source_ip: string
  result: AuditResult
  timestamp: string
  previous_hash: string
  current_hash: string
  ed25519_signature: string
  actor?: User
}

export interface Report {
  id: string
  report_uid: string
  case_id?: string
  evidence_id?: string
  generated_by: string
  generated_at: string
  report_type: ReportType
  metadata_json?: Record<string, unknown>
  generated_by_user?: User
  case?: Case
  evidence?: Evidence
}

export interface SecurityEvent {
  id: string
  event_type: string
  severity: Severity
  actor_id?: string
  actor_username?: string
  source_ip: string
  description: string
  timestamp: string
  metadata?: Record<string, unknown>
}

// ─── API Request Types ────────────────────────────────────────────────────────

export interface LoginRequest {
  username: string
  password: string
}

export interface AdminOTPRequest {
  mobile_number: string
}

export interface AdminOTPVerify {
  mobile_number: string
  otp: string
}

export interface CreateUserRequest {
  username: string
  email: string
  mobile_number?: string
  role: UserRole
  password: string
}

export interface UpdateUserRequest {
  email?: string
  mobile_number?: string
}

export interface ResetPasswordRequest {
  new_password: string
}

export interface CreateCaseRequest {
  case_reference: string
  title: string
  description?: string
  category: string
}

export interface UpdateCaseStatusRequest {
  status: CaseStatus
}

export interface CreateFolderRequest {
  folder_name: string
}

export interface RegisterEvidenceRequest {
  case_id: string
  folder_id?: string
  description?: string
  category: string
  collection_date: string
  collection_location?: string
}

export interface TransferRequest {
  evidence_id: string
  to_custodian: string
  transfer_reason: string
  transfer_notes?: string
}

export interface RejectTransferRequest {
  reason: string
}

export interface CreateKeyRequest {
  label: string
  scope: string
}

export interface AssignKeyRequest {
  officer_id?: string
  analyst_id?: string
}

export interface GenerateReportRequest {
  report_type: ReportType
  case_id?: string
  evidence_id?: string
  notes?: string
}

export interface SaveExaminationRequest {
  notes: string
}

// ─── API Response Types ───────────────────────────────────────────────────────

export interface AuthMeResponse {
  user: User
}

export interface LoginResponse {
  user: User
  message: string
}

export interface PaginatedResponse<T> {
  items: T[]
  total: number
  page: number
  page_size: number
  total_pages: number
}

export interface VerifyEvidenceResponse {
  result: VerificationResult
  computed_hash: string
  baseline_hash: string
  integrity_check_id: string
  matches: boolean
}

export interface AuditChainVerifyResponse {
  valid: boolean
  entries_verified: number
  broken_at?: string
}

export interface DashboardStats {
  total_users: number
  active_officers: number
  active_analysts: number
  open_cases: number
  total_evidence: number
  verified_evidence: number
  compromised_evidence: number
  unchecked_evidence: number
  pending_transfers: number
  security_events_24h: number
  audit_chain_valid: boolean
  audit_entries_count: number
}

export interface OfficerDashboardStats {
  my_cases_open: number
  my_cases_total: number
  my_evidence_total: number
  pending_outbound_transfers: number
  recent_evidence: Evidence[]
  recent_cases: Case[]
}

export interface AnalystDashboardStats {
  evidence_in_custody: number
  pending_incoming_transfers: number
  verifications_today: number
  reports_generated: number
  incoming_transfers: CustodyEvent[]
  custody_evidence: Evidence[]
}

export interface SystemHealthResponse {
  status: 'ok' | 'degraded' | 'down'
  services: {
    api: ServiceStatus
    database: ServiceStatus
    storage: ServiceStatus
    audit: ServiceStatus
  }
  response_times: {
    database_ms: number
    storage_ms: number
  }
  timestamp: string
  uptime_seconds: number
}

export interface EvidenceListParams {
  page?: number
  page_size?: number
  search?: string
  case_id?: string
  category?: string
  integrity_status?: IntegrityStatus
  lifecycle_status?: LifecycleStatus
  sort_by?: string
  sort_order?: 'asc' | 'desc'
}

export interface AuditLogParams {
  page?: number
  page_size?: number
  event_type?: string
  actor_id?: string
  result?: AuditResult
  date_from?: string
  date_to?: string
}

export interface SecurityEventParams {
  page?: number
  page_size?: number
  severity?: Severity
  event_type?: string
}
