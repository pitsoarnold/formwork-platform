# FormWork MVP

FormWork is the system of record for construction projects and their commercial relationships in Southern Africa.

This repository contains the Stage 1 MVP: A multi-tenant platform featuring project workspaces, document revision control, RFI workflows, and a commercial ledger. Designed to transition the industry away from fragmented WhatsApp chats and Excel spreadsheets into a secure, auditable, and role-based environment.

Core Stack: Python / FastAPI / SQLAlchemy (Backend) | React / Vite / Tailwind (Frontend) | PostgreSQL (Database).

## Requirements

- Python 3.12
- Node.js 20.19+ or 22.12+
- Docker Desktop with Docker Compose

## Configure the backend

From the repository root, create a virtual environment and install the Python
dependencies:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
```

Set `JWT_SECRET` in `.env` to a cryptographically random secret of at least 32
characters. `.env.example` uses the local database configured below; do not use
its example JWT secret outside local development.

## Start PostgreSQL and apply migrations

```powershell
docker compose up -d db
python -m alembic upgrade head
```

The initial migration creates the tenant, user, project, project-membership,
document, RFI, and outbox tables. Projects intentionally do not carry a
`tenant_id`: organization access is represented by tenant-aware
`project_memberships`. A composite foreign key ensures a membership cannot pair
a user with a different tenant.

If models change, generate and review a migration before applying it:

```powershell
python -m alembic revision --autogenerate -m "Describe the schema change"
python -m alembic upgrade head
```

## Start the backend and outbox worker

In separate PowerShell terminals at the repository root:

```powershell
.\.venv\Scripts\Activate.ps1
python -m uvicorn app.main:app --reload --port 8103
```

```powershell
.\.venv\Scripts\Activate.ps1
python -m app.workers.outbox
```

The API is available at `http://localhost:8103`; interactive API documentation
is at `http://localhost:8103/docs`. The outbox worker claims pending events with
`FOR UPDATE SKIP LOCKED`, prints each event, and records its processed time.

## Start the frontend

In another terminal:

```powershell
Set-Location frontend
npm install
Copy-Item .env.example .env
npm run dev
```

The app is available at `http://localhost:4183`. Set
`VITE_API_BASE_URL` in `frontend/.env` to override the backend URL.

The frontend supports organization registration and sign-in, a protected
project dashboard, project creation, document-link registration, and RFI
creation against a document in the same project. File storage is not included:
the document form accepts a URL for an existing file.

## Project team and commercial workflow

The main contractor can create one-time, seven-day invitation links for
subcontractors, consultants, and clients, review project members and pending
invitations, revoke invitations, and remove non-main-contractor members. The
invitation link can be accepted by an existing account with the invited email
or used during registration. Email delivery is not configured in this MVP, so
the main contractor shares the generated link with the invitee.

Project members can add document revisions without losing older file links,
archive documents, and restore archived records. RFIs support a response,
project-member assignment, and a main-contractor-controlled close/reopen
lifecycle. Archived documents cannot be linked to new RFIs.

The commercial workspace tracks the linked sequence:
**Instruction → Variation → Payment application → Certificate → Payment**.
Records retain project-scoped predecessor links, amounts in an ISO currency,
optional due dates, and status history through the transactional outbox.
Prerequisite stages and approvals are checked by the API. The MVP still uses
external document URLs; it does not upload files or send email notifications.

## Run tests and builds

From the repository root:

```powershell
python -m pytest
```

From `frontend/`:

```powershell
npm test
npm run build
```

Backend API tests use an isolated in-memory SQLite database so they can run
without Docker or a local PostgreSQL service. The production database and
migration target remain PostgreSQL.

## API outline

- `POST /api/auth/register`, `POST /api/auth/login`, and authenticated
  `GET /api/auth/me`
- `POST /api/projects` creates a project and assigns its creator the
  `main_contractor` project role
- `GET /api/projects` lists only projects where the current user's tenant-aware
  membership exists
- `GET /api/projects/{project_id}` returns a project and its documents/RFIs
- `GET` and `POST /api/projects/{project_id}/documents`
- `GET` and `POST /api/projects/{project_id}/rfis`
- `GET /api/projects/{project_id}/members`
- `GET`, `POST`, and `DELETE /api/projects/{project_id}/invitations`
- `DELETE /api/projects/{project_id}/members/{user_id}`
- `GET /api/project-invitations/{token}` and authenticated
  `POST /api/project-invitations/{token}/accept`
- `POST /api/projects/{project_id}/documents/{document_id}/revisions`
- `DELETE /api/projects/{project_id}/documents/{document_id}` to archive and
  `POST .../restore` to restore a document
- `PATCH /api/projects/{project_id}/rfis/{rfi_id}` for responses, assignment,
  and status transitions
- `GET` and `POST /api/projects/{project_id}/commercial-records`, and
  `PATCH /api/projects/{project_id}/commercial-records/{record_id}`

Every project-scoped endpoint checks the current user's project membership.
RFI creation also verifies its document belongs to that project; the database
enforces this relationship with a composite foreign key. Project, document,
RFI, tenant, and user registration changes append outbox events within the same
database transaction.
