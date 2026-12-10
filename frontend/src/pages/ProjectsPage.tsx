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
import type { Project } from '../api/types'

export function ProjectsPage() {
  const queryClient = useQueryClient()
  const [search, setSearch] = useState('')
  const [isCreateOpen, setIsCreateOpen] = useState(false)
  const [name, setName] = useState('')
  const [reference, setReference] = useState('')
  const [formError, setFormError] = useState('')

  const projectsQuery = useQuery({
    queryKey: ['projects'],
    queryFn: async () => {
      const { data } = await apiClient.get<Project[]>('/api/projects')
      return data
    },
  })

  const createProject = useMutation({
    mutationFn: async (project: { name: string; reference: string }) => {
      const { data } = await apiClient.post<Project>('/api/projects', project)
      return data
    },
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: ['projects'] })
      setName('')
      setReference('')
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
    createProject.mutate({ name, reference })
  }

  return (
    <div className="space-y-8">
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
            <p className="mt-1 text-2xl font-semibold tracking-tight text-ink">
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
            <p className="mt-1 text-2xl font-semibold tracking-tight text-ink">
              {projectsQuery.data?.filter((item) => item.status === 'active')
                .length ?? '—'}
            </p>
          </div>
        </article>
      </section>

      <section className="surface-card overflow-hidden">
        <div className="flex flex-col justify-between gap-4 border-b border-slate-100 px-5 py-5 sm:flex-row sm:items-center sm:px-6">
          <div>
            <h2 className="font-semibold text-ink">All projects</h2>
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
            <span className="mx-auto grid size-12 place-items-center rounded-2xl bg-slate-100 text-slate-500">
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
                        className="font-semibold text-ink hover:text-brand-700"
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
                      <span className={`status-pill status-${project.status}`}>
                        <span className="size-1.5 rounded-full bg-current" />
                        {project.status}
                      </span>
                    </td>
                    <td className="text-right">
                      <Link
                        to={`/projects/${project.id}`}
                        className="inline-grid size-9 place-items-center rounded-lg text-slate-400 hover:bg-brand-50 hover:text-brand-700"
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
                  className="mt-2 text-xl font-semibold text-ink"
                >
                  Create a project
                </h2>
                <p className="mt-2 text-sm leading-6 text-muted">
                  You’ll be added as this project’s main contractor.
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
