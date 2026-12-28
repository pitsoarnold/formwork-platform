import { useMutation, useQuery } from '@tanstack/react-query'
import { ArrowRight, Check, LoaderCircle } from 'lucide-react'
import { Link, useNavigate, useSearchParams } from 'react-router-dom'

import { apiClient, getApiErrorMessage } from '../api/client'
import { useAuth } from '../auth/useAuth'
import type { InvitationDetails } from '../api/types'

export function InvitationPage() {
  const [searchParams] = useSearchParams()
  const navigate = useNavigate()
  const { user, isLoading } = useAuth()
  const token = searchParams.get('token') ?? ''

  const invitationQuery = useQuery({
    queryKey: ['invitation', token],
    enabled: Boolean(token),
    queryFn: async () => {
      const { data } = await apiClient.get<InvitationDetails>(
        `/api/project-invitations/${encodeURIComponent(token)}`,
      )
      return data
    },
  })

  const acceptInvitation = useMutation({
    mutationFn: async () => {
      await apiClient.post(
        `/api/project-invitations/${encodeURIComponent(token)}/accept`,
      )
    },
    onSuccess: () => navigate('/projects', { replace: true }),
  })

  if (!token) {
    return (
      <main className="grid min-h-screen place-items-center bg-canvas p-6">
        <section className="surface-card w-full max-w-lg p-8 text-center">
          <h1 className="font-serif text-xl font-semibold text-ink">Invitation link missing</h1>
          <p className="mt-2 text-sm text-muted">
            Ask the project administrator to send you a new invitation link.
          </p>
        </section>
      </main>
    )
  }

  if (invitationQuery.isPending || isLoading) {
    return (
      <main className="grid min-h-screen place-items-center bg-canvas">
        <p className="text-sm text-muted" role="status">
          Loading invitation…
        </p>
      </main>
    )
  }

  if (invitationQuery.isError) {
    return (
      <main className="grid min-h-screen place-items-center bg-canvas p-6">
        <section className="surface-card w-full max-w-lg p-8 text-center">
          <h1 className="font-serif text-xl font-semibold text-ink">
            Invitation unavailable
          </h1>
          <p className="mt-2 text-sm text-red-700" role="alert">
            {getApiErrorMessage(invitationQuery.error)}
          </p>
          <p className="mt-2 text-xs leading-5 text-muted">
            If you already accepted this invitation or were sent a newer link,
            you can open your workspace directly.
          </p>
          <div className="mt-5 flex flex-wrap justify-center gap-3">
            <Link className="button-primary" to="/projects">
              {user ? 'Go to your projects' : 'Back to FormWork'}
            </Link>
            {!user && (
              <Link className="button-secondary" to="/login">
                Sign in
              </Link>
            )}
          </div>
        </section>
      </main>
    )
  }

  const invitation = invitationQuery.data
  if (!invitation) return null
  return (
    <main className="grid min-h-screen place-items-center bg-canvas p-6">
      <section className="surface-card w-full max-w-lg p-8">
        <img
          src="/logo.png"
          alt="FormWork"
          width={1536}
          height={1024}
          className="mx-auto h-12 w-auto object-contain"
        />
        <div className="mx-auto mt-6 grid size-11 place-items-center rounded-sm border border-slate-300 bg-slate-100 text-navy">
          <Check size={20} aria-hidden="true" />
        </div>
        <h1 className="mt-4 text-center font-serif text-2xl font-semibold text-ink">
          Join a project team
        </h1>
        <p className="mt-2 text-center leading-6 text-muted">
          You’ve been invited to join{' '}
          <span className="font-semibold text-ink">
            {invitation.project_name}
          </span>{' '}
          as a {invitation.role.replaceAll('_', ' ')}.
        </p>
        <dl className="mt-6 space-y-3 rounded-sm border border-slate-300 bg-slate-50 p-4 text-sm">
          <div className="flex justify-between gap-4">
            <dt className="text-muted">Project reference</dt>
            <dd className="font-medium text-ink">{invitation.project_reference}</dd>
          </div>
          <div className="flex justify-between gap-4">
            <dt className="text-muted">Invited email</dt>
            <dd className="font-medium text-ink">{invitation.email}</dd>
          </div>
        </dl>

        {acceptInvitation.isError && (
          <p className="form-error mt-5" role="alert">
            <span aria-hidden="true">!</span>
            {getApiErrorMessage(acceptInvitation.error)}
          </p>
        )}

        {user ? (
          <button
            type="button"
            className="button-primary mt-6 w-full"
            disabled={acceptInvitation.isPending}
            onClick={() => acceptInvitation.mutate()}
          >
            {acceptInvitation.isPending ? (
              <LoaderCircle className="animate-spin" size={17} aria-hidden="true" />
            ) : (
              <ArrowRight size={17} aria-hidden="true" />
            )}
            Accept invitation
          </button>
        ) : (
          <div className="mt-6 grid gap-3">
            <Link
              className="button-primary"
              to={`/register?invitation_token=${encodeURIComponent(token)}`}
            >
              Create account and join
            </Link>
            <Link
              className="button-secondary"
              to={`/login?invitation_token=${encodeURIComponent(token)}`}
            >
              Sign in to accept
            </Link>
          </div>
        )}
      </section>
    </main>
  )
}
