import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import { beforeEach, describe, expect, it, vi } from 'vitest'

import { LoginPage } from './LoginPage'

const { login, navigate } = vi.hoisted(() => ({
  login: vi.fn(),
  navigate: vi.fn(),
}))

vi.mock('../auth/useAuth', () => ({
  useAuth: () => ({ login }),
}))

vi.mock('react-router-dom', () => ({
  Link: 'a',
  useLocation: () => ({ state: null }),
  useNavigate: () => navigate,
  useSearchParams: () => [new URLSearchParams()],
}))

describe('LoginPage', () => {
  beforeEach(() => {
    login.mockReset()
    login.mockResolvedValue(undefined)
  })

  it('submits the entered email and password', async () => {
    render(<LoginPage />)

    fireEvent.change(screen.getByLabelText('Work email'), {
      target: { value: 'builder@example.com' },
    })
    fireEvent.change(screen.getByLabelText('Password'), {
      target: { value: 'secure-password' },
    })
    fireEvent.click(screen.getByRole('button', { name: 'Sign in' }))

    await waitFor(() => {
      expect(login).toHaveBeenCalledWith({
        email: 'builder@example.com',
        password: 'secure-password',
      })
    })
    expect(navigate).toHaveBeenCalledWith('/projects', { replace: true })
  })

  it('announces rejected sign-in requests', async () => {
    login.mockRejectedValue(new Error('Invalid email or password'))
    render(<LoginPage />)

    fireEvent.change(screen.getByLabelText('Work email'), {
      target: { value: 'builder@example.com' },
    })
    fireEvent.change(screen.getByLabelText('Password'), {
      target: { value: 'wrong-password' },
    })
    fireEvent.click(screen.getByRole('button', { name: 'Sign in' }))

    expect(await screen.findByRole('alert')).toHaveTextContent(
      'Invalid email or password',
    )
  })
})
