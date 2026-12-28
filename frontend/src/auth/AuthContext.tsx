import axios from 'axios'
import {
  useCallback,
  useEffect,
  useMemo,
  useState,
  type ReactNode,
} from 'react'

import { apiClient } from '../api/client'
import type { AuthResponse, User } from '../api/types'
import { AuthContext, type LoginInput, type RegisterInput } from './context'

function persistSession(response: AuthResponse): User {
  localStorage.setItem('formwork_access_token', response.access_token)
  return response.user
}

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null)
  const [isLoading, setIsLoading] = useState(() =>
    Boolean(localStorage.getItem('formwork_access_token')),
  )

  useEffect(() => {
    let active = true
    const token = localStorage.getItem('formwork_access_token')

    if (!token) {
      return () => {
        active = false
      }
    }

    apiClient
      .get<User>('/api/auth/me')
      .then(({ data }) => {
        if (active) setUser(data)
      })
      .catch((error: unknown) => {
        if (axios.isAxiosError(error) && error.response?.status === 401) {
          localStorage.removeItem('formwork_access_token')
        } else {
          console.error('Unable to restore the saved session.', error)
        }
        if (active) setUser(null)
      })
      .finally(() => {
        if (active) setIsLoading(false)
      })

    return () => {
      active = false
    }
  }, [])

  const login = useCallback(async (input: LoginInput) => {
    const { data } = await apiClient.post<AuthResponse>(
      '/api/auth/login',
      input,
    )
    setUser(persistSession(data))
  }, [])

  const register = useCallback(async (input: RegisterInput) => {
    const { data } = await apiClient.post<AuthResponse>(
      '/api/auth/register',
      input,
    )
    setUser(persistSession(data))
  }, [])

  const logout = useCallback(() => {
    localStorage.removeItem('formwork_access_token')
    setUser(null)
  }, [])

  useEffect(() => {
    function handleUnauthorized() {
      setUser(null)
    }
    window.addEventListener('formwork:unauthorized', handleUnauthorized)
    return () => {
      window.removeEventListener('formwork:unauthorized', handleUnauthorized)
    }
  }, [])

  const value = useMemo(
    () => ({ user, isLoading, login, register, logout }),
    [user, isLoading, login, register, logout],
  )

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}
