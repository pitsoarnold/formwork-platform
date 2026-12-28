import axios from 'axios'

export const apiClient = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL ?? 'http://localhost:8103',
  headers: {
    'Content-Type': 'application/json',
  },
})

apiClient.interceptors.request.use((config) => {
  const token = localStorage.getItem('formwork_access_token')
  if (token) {
    config.headers.Authorization = `Bearer ${token}`
  }
  return config
})

apiClient.interceptors.response.use(
  (response) => response,
  (error: unknown) => {
    if (axios.isAxiosError(error) && error.response?.status === 401) {
      const requestUrl = error.config?.url ?? ''
      const isAuthEndpoint =
        requestUrl.includes('/api/auth/login') ||
        requestUrl.includes('/api/auth/register')
      if (!isAuthEndpoint && localStorage.getItem('formwork_access_token')) {
        localStorage.removeItem('formwork_access_token')
        window.dispatchEvent(new CustomEvent('formwork:unauthorized'))
      }
    }
    return Promise.reject(error)
  },
)

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === 'object' && value !== null
}

function cleanValidationMessage(message: string): string {
  return message.replace(/^Value error,\s*/i, '').trim()
}

function formatValidationErrors(errors: unknown[]): string {
  const messages = errors.flatMap((error) => {
    if (!isRecord(error) || typeof error.msg !== 'string') {
      return []
    }

    const location = Array.isArray(error.loc)
      ? error.loc.filter(
          (part): part is string =>
            typeof part === 'string' &&
            !['body', 'query', 'path', 'header', 'cookie'].includes(part),
        )
      : []
    const field = location
      .map((part) =>
        part
          .replace(/_/g, ' ')
          .replace(/(^| )\w/g, (letter) => letter.toUpperCase()),
      )
      .join(' ')

    return [`${field ? `${field}: ` : ''}${cleanValidationMessage(error.msg)}`]
  })

  return messages.length > 0
    ? messages.join('; ')
    : 'The submitted data is invalid.'
}

export function getApiErrorMessage(error: unknown): string {
  if (axios.isAxiosError<{ detail?: unknown }>(error)) {
    const detail = error.response?.data?.detail
    if (typeof detail === 'string') {
      return detail
    }
    if (Array.isArray(detail)) {
      return formatValidationErrors(detail)
    }
    return error.message
  }
  return error instanceof Error ? error.message : 'Something went wrong.'
}
