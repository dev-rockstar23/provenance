const BASE_URL = import.meta.env.VITE_API_BASE_URL ?? '/api/v1'

// ─── Error types ──────────────────────────────────────────────────────────────

export class ApiError extends Error {
  constructor(
    public readonly status: number,
    message: string,
    public readonly data?: unknown,
  ) {
    super(message)
    this.name = 'ApiError'
  }
}

export class NetworkError extends Error {
  constructor(message = 'Network error — backend may be unreachable') {
    super(message)
    this.name = 'NetworkError'
  }
}

// ─── Core fetch wrapper ───────────────────────────────────────────────────────

async function request<T>(
  method: string,
  path: string,
  body?: unknown,
  isFormData = false,
): Promise<T> {
  const headers: HeadersInit = {}
  if (!isFormData && body !== undefined) {
    headers['Content-Type'] = 'application/json'
  }

  let response: Response
  try {
    response = await fetch(`${BASE_URL}${path}`, {
      method,
      credentials: 'include',
      headers,
      body: isFormData
        ? (body as FormData)
        : body !== undefined
        ? JSON.stringify(body)
        : undefined,
      signal: AbortSignal.timeout(30_000),
    })
  } catch (err) {
    throw new NetworkError(
      err instanceof Error ? err.message : 'Network request failed',
    )
  }

  if (response.status === 204) return undefined as T

  if (!response.ok) {
    let errorData: unknown
    try {
      errorData = await response.json()
    } catch {
      errorData = { detail: response.statusText }
    }
    const detail =
      typeof errorData === 'object' &&
      errorData !== null &&
      'detail' in errorData
        ? String((errorData as Record<string, unknown>).detail)
        : `HTTP ${response.status}`
    throw new ApiError(response.status, detail, errorData)
  }

  return response.json() as Promise<T>
}

// ─── Typed client ─────────────────────────────────────────────────────────────

export const apiClient = {
  get:      <T>(path: string)                       => request<T>('GET', path),
  post:     <T>(path: string, body?: unknown)        => request<T>('POST', path, body),
  put:      <T>(path: string, body?: unknown)        => request<T>('PUT', path, body),
  patch:    <T>(path: string, body?: unknown)        => request<T>('PATCH', path, body),
  delete:   <T>(path: string)                       => request<T>('DELETE', path),
  postForm: <T>(path: string, formData: FormData)   => request<T>('POST', path, formData, true),
}

export { BASE_URL }
