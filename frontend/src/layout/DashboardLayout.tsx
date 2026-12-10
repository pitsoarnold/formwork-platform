import { useState } from 'react'
import {
  ChevronDown,
  FolderKanban,
  LogOut,
  Menu,
  X,
} from 'lucide-react'
import { Link, NavLink, Outlet, useNavigate } from 'react-router-dom'

import { useAuth } from '../auth/useAuth'

export function DashboardLayout() {
  const { user, logout } = useAuth()
  const navigate = useNavigate()
  const [isSidebarOpen, setIsSidebarOpen] = useState(false)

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
        className={`fixed inset-y-0 left-0 z-40 flex w-[260px] flex-col border-r border-slate-200 bg-white transition-transform duration-200 lg:translate-x-0 ${
          isSidebarOpen ? 'translate-x-0' : '-translate-x-full'
        }`}
      >
        <div className="flex h-[76px] items-center justify-between border-b border-slate-100 px-6">
          <Link to="/projects" className="flex items-center gap-3 text-ink">
            <img
              src="/logo.png"
              alt="FormWork"
              width={1536}
              height={1024}
              className="h-10 w-auto max-w-[150px] object-contain"
            />
          </Link>
          <button
            type="button"
            className="icon-button lg:hidden"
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

        <div className="mt-auto border-t border-slate-100 p-4">
          <div className="flex items-center gap-3 rounded-xl px-2 py-3">
            <span className="grid size-9 shrink-0 place-items-center rounded-full bg-blue-600 text-sm font-bold text-white">
              {user?.email.slice(0, 1).toUpperCase()}
            </span>
            <div className="min-w-0 flex-1">
              <p className="truncate text-sm font-semibold text-ink">
                {user?.email}
              </p>
              <p className="mt-0.5 text-xs capitalize text-muted">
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
            className="mt-1 flex min-h-10 w-full items-center gap-3 rounded-lg px-3 text-sm font-medium text-slate-600 transition hover:bg-slate-50 hover:text-ink"
          >
            <LogOut size={17} aria-hidden="true" />
            Sign out
          </button>
        </div>
      </aside>

      <div className="min-h-screen lg:pl-[260px]">
        <header className="sticky top-0 z-20 flex h-[68px] items-center justify-between border-b border-slate-200/80 bg-white/90 px-5 backdrop-blur-md sm:px-8">
          <div className="flex items-center gap-3">
            <button
              type="button"
              className="icon-button lg:hidden"
              aria-label="Open navigation"
              aria-expanded={isSidebarOpen}
              onClick={() => setIsSidebarOpen(true)}
            >
              <Menu size={20} aria-hidden="true" />
            </button>
            <p className="text-sm font-medium text-muted">
              Project delivery workspace
            </p>
          </div>
          <div className="hidden items-center gap-2 text-xs text-muted sm:flex">
            <span className="size-2 rounded-full bg-brand-500" />
            Workspace online
          </div>
        </header>

        <main className="mx-auto w-full max-w-[1440px] px-5 py-8 sm:px-8 sm:py-10">
          <Outlet />
        </main>
      </div>
    </div>
  )
}
