import { useState, type FormEvent } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import {
  ArrowUpRight,
  BriefcaseBusiness,
  FolderKanban,
  Plus,
  Search,
  X,
} from 'lucide-react'
import { Link } from 'react-router-dom'

import { apiClient, getApiErrorMessage } from '../api/client'
import { StatusBadge } from '../components/StatusBadge'
import type { Project, ProjectRole } from '../api/types'

type CreatorRole = Extract<
  ProjectRole,
  'main_contractor' | 'client' | 'principal_agent'
>

const creatorRoleOptions: Array<{ value: CreatorRole; label: string }> = [
  { value: 'main_contractor', label: 'Main Contractor' },
  { value: 'client', label: 'Developer / Client' },
  { value: 'principal_agent', label: 'Principal Agent' },
]

const currencyOptions = ['ZAR', 'LSL', 'USD', 'BWP', 'NAD', 'EUR', 'GBP']

export function ProjectsPage() {
  const queryClient = useQueryClient()
  const [search, setSearch] = useState('')
  const [isCreateOpen, setIsCreateOpen] = useState(false)
  const [name, setName] = useState('')
  const [reference, setReference] = useState('')
  const [creatorRole, setCreatorRole] =
    useState<CreatorRole>('main_contractor')
  const [contractSum, setContractSum] = useState('0')
  const [retentionPercentage, setRetentionPercentage] = useState('5')
  const [currency, setCurrency] = useState('ZAR')
  const [formError, setFormError] = useState('')

  const projectsQuery = useQuery({
    queryKey: ['projects'],
    queryFn: async () => {
      const { data } = await apiClient.get<Project[]>('/api/projects')
      return data
    },
  })

  const createProject = useMutation({
    mutationFn: async (project: {
      name: string
      reference: string
      creator_role: CreatorRole
      original_contract_sum: string
      retention_percentage: string
      currency: string
    }) => {
      const { data } = await apiClient.post<Project>('/api/projects', project)
      return data
    },
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: ['projects'] })
      setName('')
      setReference('')
      setCreatorRole('main_contractor')
      setContractSum('0')
      setRetentionPercentage('5')
      setCurrency('ZAR')
      setIsCreateOpen(false)
    },
    onError: (error: unknown) => setFormError(getApiErrorMessage(error)),
  })

  const projects = (projectsQuery.data ?? []).filter((project) =>
    `${project.name} ${project.reference}`
      .toLowerCase()
      .includes(search.toLowerCase()),
  )

  function handleCreate(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setFormError('')
    createProject.mutate({
      name,
      reference,
      creator_role: creatorRole,
      original_contract_sum: contractSum || '0',
      retention_percentage: retentionPercentage || '0',
      currency,
    })
  }

  return (
    <div className="min-w-0 space-y-8">
      <div className="flex flex-col justify-between gap-5 sm:flex-row sm:items-end">
        <div>
          <p className="eyebrow">Workspace / Projects</p>
          <h1 className="page-title mt-2">Projects</h1>
          <p className="mt-2 text-sm text-muted">
            A clear view of the work your team is delivering.
          </p>
        </div>
        <button
          type="button"
          className="button-primary sm:w-auto"
          onClick={() => {
            setFormError('')
            setIsCreateOpen(true)
          }}
        >
          <Plus size={17} aria-hidden="true" />
          New project
        </button>
      </div>

      <section className="grid gap-4 sm:grid-cols-2">
        <article className="stat-card">
          <span className="stat-icon bg-brand-50 text-brand-700">
            <FolderKanban size={19} aria-hidden="true" />
          </span>
          <div>
            <p className="text-sm text-muted">Projects you belong to</p>
            <p className="mt-1 font-serif text-2xl font-semibold tracking-tight text-ink">
              {projectsQuery.data?.length ?? '—'}
            </p>
          </div>
        </article>
        <article className="stat-card">
          <span className="stat-icon bg-amber-50 text-amber-700">
            <BriefcaseBusiness size={19} aria-hidden="true" />
          </span>
          <div>
            <p className="text-sm text-muted">Active projects</p>
            <p className="mt-1 font-serif text-2xl font-semibold tracking-tight text-ink">
              {projectsQuery.data?.filter((item) => item.status === 'active')
                .length ?? '—'}
            </p>
          </div>
        </article>
      </section>

      <section className="surface-card overflow-hidden">
        <div className="card-header flex flex-col justify-between gap-4 px-5 py-5 sm:flex-row sm:items-center sm:px-6">
          <div>
            <h2 className="card-title">All projects</h2>
            <p className="mt-1 text-sm text-muted">
              Projects are visible to their assigned team members.
            </p>
          </div>
          <label className="search-field">
            <Search size={16} aria-hidden="true" />
            <span className="sr-only">Search projects</span>
            <input
              type="search"
              name="project-search"
              value={search}
              onChange={(event) => setSearch(event.target.value)}
              placeholder="Search projects"
            />
          </label>
        </div>

        {projectsQuery.isPending ? (
          <p className="px-6 py-12 text-center text-sm text-muted" role="status">
            Loading your projects…
          </p>
        ) : projectsQuery.isError ? (
          <p className="px-6 py-12 text-center text-sm text-red-700" role="alert">
            {getApiErrorMessage(projectsQuery.error)}
          </p>
        ) : projects.length === 0 ? (
          <div className="px-6 py-14 text-center">
            <span className="mx-auto grid size-12 place-items-center rounded-sm border border-slate-300 bg-slate-100 text-slate-600">
              <FolderKanban size={21} aria-hidden="true" />
            </span>
            <h3 className="mt-4 font-semibold text-ink">
              {search ? 'No matching projects' : 'Your project list is ready'}
            </h3>
            <p className="mx-auto mt-2 max-w-sm text-sm leading-6 text-muted">
              {search
                ? 'Try another project name or reference.'
                : 'If you have a project invitation, open its link to join the team. You can also create a project if you are starting one.'}
            </p>
            {!search && (
              <button
                type="button"
                className="button-secondary mx-auto mt-5"
                onClick={() => setIsCreateOpen(true)}
              >
                <Plus size={16} aria-hidden="true" />
                Create a project
              </button>
            )}
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="data-table min-w-[690px]">
              <thead>
                <tr>
                  <th scope="col">Project</th>
                  <th scope="col">Reference</th>
                  <th scope="col">Your role</th>
                  <th scope="col">Status</th>
                  <th scope="col">
                    <span className="sr-only">Open project</span>
                  </th>
                </tr>
              </thead>
              <tbody>
                {projects.map((project) => (
                  <tr key={project.id}>
                    <td>
                      <Link
                        to={`/projects/${project.id}`}
                        className="font-semibold text-ink hover:text-navy"
                      >
                        {project.name}
                      </Link>
                    </td>
                    <td>
                      <span className="reference-chip">{project.reference}</span>
                    </td>
                    <td className="capitalize">
                      {project.role?.replaceAll('_', ' ') ?? 'Team member'}
                    </td>
                    <td>
                      <StatusBadge status={project.status} />
                    </td>
                    <td className="text-right">
                      <Link
                        to={`/projects/${project.id}`}
                        className="inline-grid size-9 place-items-center rounded-sm text-slate-500 hover:bg-slate-100 hover:text-navy"
                        aria-label={`Open ${project.name}`}
                      >
                        <ArrowUpRight size={17} aria-hidden="true" />
                      </Link>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>

      {isCreateOpen && (
        <div
          className="modal-backdrop"
          onMouseDown={(event) => {
            if (event.target === event.currentTarget) setIsCreateOpen(false)
          }}
        >
          <section
            className="modal-card"
            role="dialog"
            aria-modal="true"
            aria-labelledby="create-project-title"
          >
            <div className="flex items-start justify-between gap-4">
              <div>
                <p className="eyebrow">Project setup</p>
                <h2
                  id="create-project-title"
                  className="mt-2 font-serif text-xl font-semibold text-ink"
                >
                  Create a project
                </h2>
                <p className="mt-2 text-sm leading-6 text-muted">
                  You’ll be added to this project in the role you choose below.
                </p>
              </div>
              <button
                type="button"
                className="icon-button -mr-1 -mt-1"
                aria-label="Close dialog"
                onClick={() => setIsCreateOpen(false)}
              >
                <X size={18} aria-hidden="true" />
              </button>
            </div>
            <form onSubmit={handleCreate} className="mt-6 space-y-4">
              <div className="field">
                <label htmlFor="project-name">Project name</label>
                <input
                  id="project-name"
                  name="name"
                  value={name}
                  onChange={(event) => setName(event.target.value)}
                  maxLength={200}
                  required
                />
              </div>
              <div className="grid gap-4 sm:grid-cols-2">
                <div className="field">
                  <label htmlFor="project-reference">Project reference</label>
                  <input
                    id="project-reference"
                    name="reference"
                    value={reference}
                    onChange={(event) => setReference(event.target.value)}
                    maxLength={100}
                    required
                  />
                </div>
                <div className="field">
                  <label htmlFor="project-creator-role">Your project role</label>
                  <select
                    id="project-creator-role"
                    name="creator_role"
                    value={creatorRole}
                    onChange={(event) =>
                      setCreatorRole(event.target.value as CreatorRole)
                    }
                  >
                    {creatorRoleOptions.map((option) => (
                      <option key={option.value} value={option.value}>
                        {option.label}
                      </option>
                    ))}
                  </select>
                </div>
              </div>
              <div className="grid gap-4 sm:grid-cols-3">
                <div className="field sm:col-span-1">
                  <label htmlFor="project-currency">Currency</label>
                  <select
                    id="project-currency"
                    name="currency"
                    value={currency}
                    onChange={(event) => setCurrency(event.target.value)}
                  >
                    {currencyOptions.map((code) => (
                      <option key={code} value={code}>
                        {code}
                      </option>
                    ))}
                  </select>
                </div>
                <div className="field sm:col-span-1">
                  <label htmlFor="project-contract-sum">Contract sum</label>
                  <input
                    id="project-contract-sum"
                    name="original_contract_sum"
                    type="number"
                    min="0"
                    step="0.01"
                    value={contractSum}
                    onChange={(event) => setContractSum(event.target.value)}
                    required
                  />
                </div>
                <div className="field sm:col-span-1">
                  <label htmlFor="project-retention">Retention (%)</label>
                  <input
                    id="project-retention"
                    name="retention_percentage"
                    type="number"
                    min="0"
                    max="100"
                    step="0.01"
                    value={retentionPercentage}
                    onChange={(event) =>
                      setRetentionPercentage(event.target.value)
                    }
                    required
                  />
                </div>
              </div>
              {formError && (
                <p className="form-error" role="alert">
                  <span aria-hidden="true">!</span>
                  {formError}
                </p>
              )}
              <div className="flex flex-col-reverse gap-3 pt-2 sm:flex-row sm:justify-end">
                <button
                  type="button"
                  className="button-secondary"
                  onClick={() => setIsCreateOpen(false)}
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  className="button-primary sm:w-auto"
                  disabled={createProject.isPending}
                >
                  {createProject.isPending ? 'Creating…' : 'Create project'}
                </button>
              </div>
            </form>
          </section>
        </div>
      )}
    </div>
  )
}
