import { useState, type FormEvent } from 'react'
import { ArrowRight, ShieldCheck } from 'lucide-react'
import { Link, useLocation, useNavigate, useSearchParams } from 'react-router-dom'

import { getApiErrorMessage } from '../api/client'
import { useAuth } from '../auth/useAuth'

const currentYear = new Date().getFullYear()

export function LoginPage() {
  const { login } = useAuth()
  const navigate = useNavigate()
  const location = useLocation()
  const [searchParams] = useSearchParams()
  const invitationToken = searchParams.get('invitation_token')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState('')
  const [isSubmitting, setIsSubmitting] = useState(false)

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setError('')
    setIsSubmitting(true)
    try {
      await login({ email, password })
      const destination = invitationToken
        ? `/invitations/accept?token=${encodeURIComponent(invitationToken)}`
        : location.state?.from?.pathname ?? '/projects'
      navigate(destination, { replace: true })
    } catch (requestError) {
      setError(getApiErrorMessage(requestError))
    } finally {
      setIsSubmitting(false)
    }
  }

  return (
    <main className="grid min-h-screen bg-white lg:grid-cols-[1fr_0.92fr]">
      <section className="flex flex-col px-6 py-7 sm:px-10 lg:px-14">
        <Link
          to="/login"
          className="flex w-fit items-center gap-3 text-ink"
          aria-label="FormWork home"
        >
          <img
            src="/logo.png"
            alt="FormWork"
            width={1536}
            height={1024}
            className="h-12 w-auto object-contain"
          />
        </Link>

        <div className="mx-auto my-auto w-full max-w-[410px] py-14">
          <p className="mb-3 text-sm font-semibold uppercase tracking-[0.18em] text-brand-700">
            Welcome back
          </p>
          <h1 className="font-serif text-3xl font-semibold tracking-tight text-ink">
            Sign in to your workspace
          </h1>
          <p className="mt-3 text-sm leading-6 text-muted">
            Keep your projects, documents, and teams moving together.
          </p>

          <form onSubmit={handleSubmit} className="mt-9 space-y-5">
            <div className="field">
              <label htmlFor="email">Work email</label>
              <input
                id="email"
                name="email"
                type="email"
                autoComplete="email"
                value={email}
                onChange={(event) => setEmail(event.target.value)}
                placeholder="you@company.com"
                required
              />
            </div>
            <div className="field">
              <div className="flex items-center justify-between">
                <label htmlFor="password">Password</label>
              </div>
              <input
                id="password"
                name="password"
                type="password"
                autoComplete="current-password"
                value={password}
                onChange={(event) => setPassword(event.target.value)}
                required
              />
            </div>

            {error && (
              <p className="form-error" role="alert">
                <span aria-hidden="true">!</span>
                {error}
              </p>
            )}

            <button
              className="button-primary w-full"
              type="submit"
              disabled={isSubmitting}
            >
              {isSubmitting ? 'Signing in…' : 'Sign in'}
              {!isSubmitting && <ArrowRight size={17} aria-hidden="true" />}
            </button>
          </form>

          <p className="mt-7 text-center text-sm text-muted">
            New to FormWork?{' '}
            <Link
              to={
                invitationToken
                  ? `/register?invitation_token=${encodeURIComponent(invitationToken)}`
                  : '/register'
              }
              className="font-semibold text-brand-700 hover:text-brand-600"
            >
              Create an account
            </Link>
          </p>
        </div>

        <p className="text-xs text-muted">
          © {currentYear} FormWork Technologies
        </p>
      </section>

      <aside className="relative hidden overflow-hidden bg-ink px-12 py-14 text-white lg:flex lg:flex-col lg:justify-between">
        <div className="absolute -right-36 -top-32 size-[520px] rounded-full border border-white/10" />
        <div className="absolute -right-14 -top-10 size-[350px] rounded-full border border-white/10" />
        <div className="absolute -bottom-48 -left-20 size-[440px] rounded-full bg-brand-600/20 blur-3xl" />

        <div className="relative max-w-lg">
          <span className="inline-flex items-center gap-2 rounded-sm border border-white/15 bg-white/5 px-3 py-1.5 text-xs font-medium text-white/80">
            <span className="size-1.5 rounded-full bg-blue-400" />
            The project delivery workspace
          </span>
          <h2 className="mt-10 font-serif text-4xl font-semibold leading-[1.14] tracking-tight">
            The right details,
            <br />
            with the right team,
            <br />
            at the right time.
          </h2>
          <p className="mt-5 max-w-md text-sm leading-7 text-white/65">
            Bring the construction payment chain into focus—from the first
            project document to the final certificate.
          </p>
        </div>

        <div className="relative rounded-sm border border-white/20 bg-white/[0.06] p-5">
          <div className="flex items-start gap-4">
            <span className="grid size-10 shrink-0 place-items-center rounded-sm bg-brand-500/20 text-blue-200">
              <ShieldCheck size={20} aria-hidden="true" />
            </span>
            <div>
              <p className="font-medium">Built for the whole project team</p>
              <p className="mt-1 text-sm leading-6 text-white/60">
                Clear organization and project roles keep every collaboration
                in the right place.
              </p>
            </div>
          </div>
        </div>
      </aside>
    </main>
  )
}
