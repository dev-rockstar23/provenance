import { stubDelay, log } from './utils'
import { MOCK_ADMIN, MOCK_OFFICER, MOCK_ANALYST } from './data'
import type { LoginRequest, AdminOTPRequest, AdminOTPVerify, LoginResponse, AuthMeResponse, User } from '../types'
import { ApiError } from '../client'

// Simulate a session in memory for the stub layer
let currentUser: User | null = null

export const authStub = {
  login: async (body: LoginRequest): Promise<LoginResponse> => {
    log('POST', '/auth/login')
    await stubDelay()
    if (body.username === 'off.verma' && body.password === 'password123') {
      currentUser = MOCK_OFFICER
      return { user: MOCK_OFFICER, message: 'Login successful' }
    }
    if (body.username === 'ana.mehta' && body.password === 'password123') {
      currentUser = MOCK_ANALYST
      return { user: MOCK_ANALYST, message: 'Login successful' }
    }
    if (body.username === 'off.gupta' && body.password === 'password123') {
      currentUser = MOCK_ANALYST
      return { user: MOCK_ANALYST, message: 'Login successful' }
    }
    throw new ApiError(401, 'Invalid username or password')
  },

  adminOTPRequest: async (body: AdminOTPRequest): Promise<{ message: string }> => {
    log('POST', '/auth/admin/otp/request')
    await stubDelay()
    if (body.mobile_number === '9876543210') {
      console.log('%c[STUB OTP] 123456 sent to mobile (simulated)', 'color: #F59E0B; font-family: monospace')
      return { message: 'OTP sent successfully' }
    }
    throw new ApiError(404, 'No admin account found for this mobile number')
  },

  adminOTPVerify: async (body: AdminOTPVerify): Promise<LoginResponse> => {
    log('POST', '/auth/admin/otp/verify')
    await stubDelay()
    if (body.otp === '123456') {
      currentUser = MOCK_ADMIN
      return { user: MOCK_ADMIN, message: 'OTP verified successfully' }
    }
    throw new ApiError(401, 'Invalid or expired OTP')
  },

  logout: async (): Promise<void> => {
    log('POST', '/auth/logout')
    await stubDelay(100, 300)
    currentUser = null
  },

  me: async (): Promise<AuthMeResponse> => {
    log('GET', '/auth/me')
    await stubDelay(100, 300)
    if (!currentUser) throw new ApiError(401, 'Not authenticated')
    return { user: currentUser }
  },
}
