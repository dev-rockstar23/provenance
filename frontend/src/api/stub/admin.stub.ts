import { stubDelay, log } from './utils'
import { MOCK_USERS, MOCK_ADMIN_STATS, MOCK_KEYS } from './data'
import type {
  User, KeyRecord, PaginatedResponse, DashboardStats,
  CreateUserRequest, CreateKeyRequest, AssignKeyRequest,
} from '../types'
import { ApiError } from '../client'

// In-memory mutable copies for stub CRUD
let users = [...MOCK_USERS]
let keys = [...MOCK_KEYS]

export const adminStub = {
  getDashboardStats: async (): Promise<DashboardStats> => {
    log('GET', '/admin/dashboard/stats')
    await stubDelay()
    return MOCK_ADMIN_STATS
  },

  listUsers: async (): Promise<PaginatedResponse<User>> => {
    log('GET', '/admin/users')
    await stubDelay()
    return { items: users, total: users.length, page: 1, page_size: 20, total_pages: 1 }
  },

  createUser: async (body: CreateUserRequest): Promise<User> => {
    log('POST', '/admin/users')
    await stubDelay()
    if (users.find(u => u.username === body.username)) {
      throw new ApiError(409, 'Username already exists')
    }
    const newUser: User = {
      id: `usr-${Date.now()}`,
      username: body.username,
      email: body.email,
      mobile_number: body.mobile_number,
      role: body.role,
      is_active: true,
      created_at: new Date().toISOString(),
      failed_login_attempts: 0,
    }
    users = [...users, newUser]
    return newUser
  },

  updateUser: async (id: string, body: Partial<User>): Promise<User> => {
    log('PUT', `/admin/users/${id}`)
    await stubDelay()
    const idx = users.findIndex(u => u.id === id)
    if (idx === -1) throw new ApiError(404, 'User not found')
    users[idx] = { ...users[idx], ...body }
    return users[idx]
  },

  activateUser: async (id: string): Promise<User> => {
    log('PATCH', `/admin/users/${id}/activate`)
    await stubDelay()
    const idx = users.findIndex(u => u.id === id)
    if (idx === -1) throw new ApiError(404, 'User not found')
    users[idx] = { ...users[idx], is_active: true }
    return users[idx]
  },

  deactivateUser: async (id: string): Promise<User> => {
    log('PATCH', `/admin/users/${id}/deactivate`)
    await stubDelay()
    const idx = users.findIndex(u => u.id === id)
    if (idx === -1) throw new ApiError(404, 'User not found')
    users[idx] = { ...users[idx], is_active: false }
    return users[idx]
  },

  unlockUser: async (id: string): Promise<User> => {
    log('PATCH', `/admin/users/${id}/unlock`)
    await stubDelay()
    const idx = users.findIndex(u => u.id === id)
    if (idx === -1) throw new ApiError(404, 'User not found')
    users[idx] = { ...users[idx], locked_until: undefined, failed_login_attempts: 0 }
    return users[idx]
  },

  listKeys: async (): Promise<PaginatedResponse<KeyRecord>> => {
    log('GET', '/admin/keys')
    await stubDelay()
    return { items: keys, total: keys.length, page: 1, page_size: 20, total_pages: 1 }
  },

  createKey: async (body: CreateKeyRequest): Promise<KeyRecord> => {
    log('POST', '/admin/keys')
    await stubDelay()
    const newKey: KeyRecord = {
      id: `key-${Date.now()}`,
      key_uid: `k-${body.scope}-${Date.now()}`,
      label: body.label,
      scope: body.scope,
      version: 1,
      status: 'active',
      created_by: MOCK_USERS[0].id,
      created_at: new Date().toISOString(),
      created_by_user: MOCK_USERS[0],
    }
    keys = [...keys, newKey]
    return newKey
  },

  assignKey: async (uid: string, body: AssignKeyRequest): Promise<KeyRecord> => {
    log('POST', `/admin/keys/${uid}/assign`)
    await stubDelay()
    const idx = keys.findIndex(k => k.key_uid === uid)
    if (idx === -1) throw new ApiError(404, 'Key not found')
    keys[idx] = { ...keys[idx], status: 'assigned', assigned_officer: body.officer_id, assigned_analyst: body.analyst_id }
    return keys[idx]
  },

  rotateKey: async (uid: string): Promise<KeyRecord> => {
    log('POST', `/admin/keys/${uid}/rotate`)
    await stubDelay()
    const idx = keys.findIndex(k => k.key_uid === uid)
    if (idx === -1) throw new ApiError(404, 'Key not found')
    keys[idx] = { ...keys[idx], version: keys[idx].version + 1, rotated_at: new Date().toISOString() }
    return keys[idx]
  },

  revokeKey: async (uid: string): Promise<KeyRecord> => {
    log('POST', `/admin/keys/${uid}/revoke`)
    await stubDelay()
    const idx = keys.findIndex(k => k.key_uid === uid)
    if (idx === -1) throw new ApiError(404, 'Key not found')
    keys[idx] = { ...keys[idx], status: 'revoked', revoked_at: new Date().toISOString() }
    return keys[idx]
  },

  retireKey: async (uid: string): Promise<KeyRecord> => {
    log('POST', `/admin/keys/${uid}/retire`)
    await stubDelay()
    const idx = keys.findIndex(k => k.key_uid === uid)
    if (idx === -1) throw new ApiError(404, 'Key not found')
    keys[idx] = { ...keys[idx], status: 'retired', retired_at: new Date().toISOString() }
    return keys[idx]
  },
}
