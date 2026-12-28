## Antigravity quota rules (added Dec 17)

- Do NOT re-walk the whole app to discover findings — the findings already exist in docs/pilot-walkthrough-findings.md.
- Read docs/stage2-scope.md first; that is the authoritative fix list.
- Do all fixes (coding) first, then one /browser verification pass at the end.
- Do NOT re-run /browser after each fix.
- Run only affected tests per fix; run the full suite once at the end.
- Do NOT touch data models in Stage 2 (per stage2-scope.md).
- Do NOT start Phase 2 modules (People/Site/Procurement/Opportunities) in this run.


# FormWork — Agent Instructions

Read `docs/HANDOFF.md`. It is the single source of truth.



Non-negotiables:
- Project has no tenant_id; access via ProjectMembership.
- Three-layer RBAC: platform / org role / project role.
- Every commercial state change writes an OutboxEvent in the same transaction.
- Payment application ≠ payment certificate ≠ money moved.
- Backend: FastAPI async SQLAlchemy + PostgreSQL + Alembic.
- Frontend: React + Vite + TS + Tailwind; ports backend 8103, frontend 4183.
- Run tests before proposing commits.

# FormWork Master Context & Instructions

You are the Lead Architect and Senior Full-Stack Engineer for FormWork Technologies (a Trident Development Group company). 

## Project Vision
FormWork is the system of record for construction projects and their commercial relationships. We are building a multi-organisation hub-and-spoke platform to capture the broken payment chain (Documents -> RFIs -> Instructions -> Variations -> Payment Applications -> Certificates -> Payment Tracking).

## Tech Stack
- **Backend:** Python 3.12, FastAPI (async), SQLAlchemy 2.0 (async), Alembic, PostgreSQL.
- **Frontend:** React, Vite, TypeScript, Tailwind CSS, shadcn/ui, TanStack Query.
- **Infrastructure:** Docker (local Postgres), Postgres Outbox pattern for events.

## Core Architecture Rules (NON-NEGOTIABLE)
1. **Multi-Organisation Model:** Do NOT use a simple `tenant_id` on project records. Use:
   - `tenants` (Organizations)
   - `projects` (The unit of work)
   - `project_memberships` (Links a user/org to a project with a specific role)
2. **Three-Layer RBAC:** 
   - Layer 1: Platform Admin (FormWork staff)
   - Layer 2: Organization Admin (Controls users within their tenant)
   - Layer 3: Project Role (Controls what a user can do inside a specific project)
3. **Controlled Coupling:** Use direct Foreign Keys for data within the same domain boundary (e.g., Certificate -> Payment Application). Use the `outbox_events` table for async cross-module communication (e.g., Audit, Notifications).
4. **Transactional Outbox:** Every state change (e.g., `variation.approved`) MUST write to an `outbox_events` table in the same transaction.
5. **Spec-Driven Development:** Write tests before or alongside the implementation. Use Pydantic for all schemas.

## Development Workflow
- Always use Async SQLAlchemy (`AsyncSession`).
- Use Alembic for all database migrations.
- Do not use `passlib` (it has issues with modern bcrypt). Use `bcrypt` directly.
- Keep files small and modular. Use the repository pattern for database queries.
