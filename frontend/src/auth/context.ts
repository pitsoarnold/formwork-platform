import { createContext } from 'react'

import type { User } from '../api/types'

export interface RegisterInput {
  tenant_name: string
  email: string
  password: string
  invitation_token?: string
}

export interface LoginInput {
  email: string
  password: string
}

interface AuthContextValue {
  user: User | null
  isLoading: boolean
  login: (input: LoginInput) => Promise<void>
  register: (input: RegisterInput) => Promise<void>
  logout: () => void
}

export const AuthContext = createContext<AuthContextValue | null>(null)
