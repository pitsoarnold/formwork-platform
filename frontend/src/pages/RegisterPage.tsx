import { useState, type FormEvent } from 'react'
import { ArrowRight } from 'lucide-react'
import { Link, useNavigate, useSearchParams } from 'react-router-dom'

import { getApiErrorMessage } from '../api/client'
import { useAuth } from '../auth/useAuth'

const currentYear = new Date().getFullYear()

export function RegisterPage() {
  const { register } = useAuth()
  const navigate = useNavigate()
  const [searchParams] = useSearchParams()
  const invitationToken = searchParams.get('invitation_token')
  const [tenantName, setTenantName] = useState('')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState<string>('')
  const [isSubmitting, setIsSubmitting] = useState(false)

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setError('')
    setIsSubmitting(true)
    try {
      await register({
        tenant_name: tenantName,
        email,
        password,
        ...(invitationToken ? { invitation_token: invitationToken } : {}),
      })
      navigate('/projects', { replace: true })
    } catch (requestError) {
      const errorMessage = getApiErrorMessage(requestError)
      setError(errorMessage)
    } finally {
      setIsSubmitting(false)
    }
  }

  return (
    <main className="grid min-h-screen bg-white lg:grid-cols-[1fr_0.92fr]">
      <section className="flex flex-col px-6 py-7 sm:px-10 lg:px-14">
        <Link
          to="/register"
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

        <div className="mx-auto my-auto w-full max-w-[410px] py-12">
          <p className="mb-3 text-sm font-semibold uppercase tracking-[0.18em] text-brand-700">
            Get started
          </p>
          <h1 className="font-serif text-3xl font-semibold tracking-tight text-ink">
            Create your organization
          </h1>
          <p className="mt-3 text-sm leading-6 text-muted">
            {invitationToken
              ? 'Create your organization account to join the invited project.'
              : 'Set up your workspace and invite your project team as you grow.'}
          </p>

          <form onSubmit={handleSubmit} className="mt-8 space-y-4">
            <div className="field">
              <label htmlFor="tenant-name">Organization name</label>
              <input
                id="tenant-name"
                name="tenant_name"
                type="text"
                autoComplete="organization"
                value={tenantName}
                onChange={(event) => setTenantName(event.target.value)}
                required
              />
            </div>
            <div className="field">
              <label htmlFor="email">Work email</label>
              <input
                id="email"
                name="email"
                type="email"
                autoComplete="email"
                value={email}
                onChange={(event) => setEmail(event.target.value)}
                required
              />
            </div>
            <div className="field">
              <label htmlFor="password">Password</label>
              <input
                id="password"
                name="password"
                type="password"
                autoComplete="new-password"
                minLength={8}
                maxLength={72}
                value={password}
                onChange={(event) => setPassword(event.target.value)}
                aria-describedby="password-hint"
                required
              />
              <p id="password-hint" className="field-hint">
                Use at least 8 characters.
              </p>
            </div>

            {error && (
              <p className="form-error" role="alert" aria-live="assertive">
                <span aria-hidden="true">!</span>
                {error}
              </p>
            )}

            <button
              className="button-primary w-full"
              type="submit"
              disabled={isSubmitting}
            >
              {isSubmitting ? 'Creating workspace…' : 'Create workspace'}
              {!isSubmitting && <ArrowRight size={17} aria-hidden="true" />}
            </button>
          </form>

          <p className="mt-7 text-center text-sm text-muted">
            Already have an account?{' '}
            <Link
              to={
                invitationToken
                  ? `/login?invitation_token=${encodeURIComponent(invitationToken)}`
                  : '/login'
              }
              className="font-semibold text-brand-700 hover:text-brand-600"
            >
              Sign in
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
        <div className="relative max-w-lg">
          <span className="text-sm font-semibold uppercase tracking-[0.2em] text-blue-300">
            One connected project record
          </span>
          <h2 className="mt-8 font-serif text-4xl font-semibold leading-[1.14] tracking-tight">
            Make the project
            <br />
            story easier to follow.
          </h2>
          <p className="mt-5 max-w-md text-sm leading-7 text-white/65">
            Keep documents, RFIs, instructions, variations, and payment
            milestones connected to the work they support.
          </p>
        </div>
        <p className="relative text-sm text-white/55">
          Clear records. Better collaboration. Stronger delivery.
        </p>
      </aside>
    </main>
  )
}
