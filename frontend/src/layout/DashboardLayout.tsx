import { useState } from 'react'
import {
  ChevronDown,
  ChevronRight,
  FolderKanban,
  LogOut,
  Menu,
  X,
} from 'lucide-react'
import { useQuery } from '@tanstack/react-query'
import {
  Link,
  NavLink,
  Outlet,
  useNavigate,
  useParams,
} from 'react-router-dom'

import { apiClient } from '../api/client'
import { useAuth } from '../auth/useAuth'
import type { ProjectDetail } from '../api/types'

export function DashboardLayout() {
  const { user, logout } = useAuth()
  const navigate = useNavigate()
  const { projectId } = useParams<{ projectId: string }>()
  const [isSidebarOpen, setIsSidebarOpen] = useState(false)
  const projectQuery = useQuery({
    queryKey: ['project', projectId],
    enabled: Boolean(projectId),
    queryFn: async () => {
      const { data } = await apiClient.get<ProjectDetail>(
        `/api/projects/${projectId}`,
      )
      return data
    },
  })

  function handleLogout() {
    logout()
    navigate('/login', { replace: true })
  }

  return (
    <div className="min-h-screen bg-canvas">
      {isSidebarOpen && (
        <button
          type="button"
          className="fixed inset-0 z-30 bg-ink/40 lg:hidden"
          aria-label="Close navigation"
          onClick={() => setIsSidebarOpen(false)}
        />
      )}

      <aside
        className={`fixed inset-y-0 left-0 z-40 flex w-[260px] flex-col border-r border-slate-800 bg-[#0F172A] text-slate-300 transition-transform duration-200 lg:translate-x-0 ${
          isSidebarOpen ? 'translate-x-0' : '-translate-x-full'
        }`}
      >
        <div className="flex h-[68px] items-center justify-between border-b border-slate-200 bg-white p-4">
          <Link
            to="/projects"
            className="flex items-center"
          >
            <img
              src="/logo.png"
              alt="FormWork"
              width={1536}
              height={1024}
              className="h-9 w-auto max-w-[160px] object-contain"
            />
          </Link>
          <button
            type="button"
            className="icon-button text-slate-300 hover:bg-slate-800 hover:text-white lg:hidden"
            aria-label="Close navigation"
            onClick={() => setIsSidebarOpen(false)}
          >
            <X size={19} aria-hidden="true" />
          </button>
        </div>

        <div className="px-4 pt-7">
          <p className="sidebar-label">Workspace</p>
          <NavLink
            to="/projects"
            end
            onClick={() => setIsSidebarOpen(false)}
            className={({ isActive }) =>
              `sidebar-link ${isActive ? 'sidebar-link-active' : ''}`
            }
          >
            <FolderKanban size={18} aria-hidden="true" />
            <span>Projects</span>
          </NavLink>
        </div>

        <div className="mt-auto border-t border-slate-800 p-4">
          <div className="flex items-center gap-3 px-2 py-3">
            <span className="grid size-9 shrink-0 place-items-center rounded-sm bg-navy text-sm font-bold text-white">
              {user?.email.slice(0, 1).toUpperCase()}
            </span>
            <div className="min-w-0 flex-1">
              <p className="truncate text-sm font-semibold text-white">
                {user?.email}
              </p>
              <p className="mt-0.5 text-xs capitalize text-slate-400">
                Organization {user?.role === 'org_admin' ? 'admin' : 'member'}
              </p>
            </div>
            <ChevronDown
              size={16}
              className="text-slate-400"
              aria-hidden="true"
            />
          </div>
          <button
            type="button"
            onClick={handleLogout}
            className="mt-1 flex min-h-10 w-full items-center gap-3 rounded-sm px-3 text-sm font-medium text-slate-300 hover:bg-slate-800 hover:text-white"
          >
            <LogOut size={17} aria-hidden="true" />
            Sign out
          </button>
        </div>
      </aside>

      <div className="min-h-screen min-w-0 lg:pl-[260px]">
        <header className="sticky top-0 z-20 flex h-[68px] items-center justify-between border-b border-slate-200 bg-white px-5 sm:px-8">
          <div className="flex min-w-0 items-center gap-3">
            <button
              type="button"
              className="icon-button lg:hidden"
              aria-label="Open navigation"
              aria-expanded={isSidebarOpen}
              onClick={() => setIsSidebarOpen(true)}
            >
              <Menu size={20} aria-hidden="true" />
            </button>
            <nav aria-label="Breadcrumb" className="min-w-0">
              <ol className="flex items-center gap-1.5 truncate text-xs sm:text-sm">
                <li className="font-medium text-slate-500">Workspace</li>
                <li aria-hidden="true">
                  <ChevronRight size={14} className="text-slate-400" />
                </li>
                <li>
                  {projectId ? (
                    <Link
                      to="/projects"
                      className="font-medium text-slate-500 hover:text-navy"
                    >
                      Projects
                    </Link>
                  ) : (
                    <span
                      className="font-semibold text-ink"
                      aria-current="page"
                    >
                      Projects
                    </span>
                  )}
                </li>
                {projectId && (
                  <>
                    <li aria-hidden="true">
                      <ChevronRight size={14} className="text-slate-400" />
                    </li>
                    <li
                      className="truncate font-semibold text-ink"
                      aria-current="page"
                    >
                      {projectQuery.data?.name ?? 'Project record'}
                    </li>
                  </>
                )}
              </ol>
            </nav>
          </div>
          <div className="hidden items-center gap-2 text-[11px] font-semibold uppercase tracking-wide text-slate-500 sm:flex">
            <span className="size-2 bg-green-800" />
            Workspace online
          </div>
        </header>

        <main className="mx-auto w-full min-w-0 max-w-[1440px] px-5 py-7 sm:px-8 sm:py-8">
          <Outlet />
        </main>
      </div>
    </div>
  )
}
