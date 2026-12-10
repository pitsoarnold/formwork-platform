import { fireEvent, render, screen } from '@testing-library/react'
import { beforeEach, describe, expect, it, vi } from 'vitest'

import { RegisterPage } from './RegisterPage'

const { register, navigate } = vi.hoisted(() => ({
  register: vi.fn(),
  navigate: vi.fn(),
}))

vi.mock('../auth/useAuth', () => ({
  useAuth: () => ({ register }),
}))

vi.mock('react-router-dom', () => ({
  Link: 'a',
  useNavigate: () => navigate,
  useSearchParams: () => [new URLSearchParams()],
}))

describe('RegisterPage', () => {
  beforeEach(() => {
    register.mockReset()
    navigate.mockReset()
  })

  it('renders structured validation errors as readable text', async () => {
    register.mockRejectedValue({
      isAxiosError: true,
      message: 'Request failed',
      response: {
        data: {
          detail: [
            {
              type: 'value_error',
              loc: ['body', 'email'],
              msg: 'value is not a valid email address',
            },
          ],
        },
      },
    })
    render(<RegisterPage />)

    fireEvent.change(screen.getByLabelText('Organization name'), {
      target: { value: 'Thaba Bosiu Civils' },
    })
    fireEvent.change(screen.getByLabelText('Work email'), {
      target: { value: 'builder@example.com' },
    })
    fireEvent.change(screen.getByLabelText('Password'), {
      target: { value: 'password123' },
    })
    fireEvent.click(screen.getByRole('button', { name: 'Create workspace' }))

    expect(await screen.findByRole('alert')).toHaveTextContent(
      'Email: value is not a valid email address',
    )
  })
})
