Here is the fully updated `docs/HANDOFF.md`. Save over the existing file, then commit.

---

# FORMWORK — SESSION HANDOFF

**Handoff date:** December 28, 2026
**Repo:** `C:\Users\pitso\OneDrive\Documents\GitHub\formwork`
**Remote:** `https://github.com/pitsoarnold/formwork-platform`
**Branch:** `main`
**Latest commits on `origin/main`:**
- `5539653` — fix(frontend): Stage 2 UX blockers/highs, mobile overflow, error handling
- `8661b3e` — fix(backend): Stage 2 blockers and RBAC/invitation fixes
- `8fd48bb` — docs: add Stage 1 multi-stakeholder walkthrough findings
**Parent company:** Trident Development Group
**Product:** FormWork Technologies

---

## 0. How to use this file

Paste **Sections 0–6** into a new AI session as the opening message. Sections 7+ are reference — paste them only when working on that specific area.

---

## 1. What FormWork is (60-second version)

**FormWork is the system of record for construction projects and their commercial relationships in Southern Africa.**

It is a **multi-organisation web platform** (not desktop) that connects the Developer, Main Contractor, Quantity Surveyor, Architect/Engineer, and Subcontractors in one secure workspace. It tracks the **commercial chain** end-to-end:

> Document → RFI → Instruction → Variation → Assessment → Payment Application → Payment Certificate → Payment Tracking

The problem: construction projects in Southern Africa run on WhatsApp, Excel, and paper; the commercial chain breaks between instruction and payment, causing disputes and 60–120 day payment delays. FormWork provides the traceable, auditable record.

**Positioning:** "Lesotho as the proof. South Africa as the market." Government oversight is a later phase, not a current promise.

**Do NOT describe FormWork as:** a generic CRM, a Procore clone, an accounting system, a design tool, or a payment processor. It does not move money — it tracks the process around money.

---

## 2. Corporate structure

- **Trident Development Group** — holding company, owns IP, cap table.
- **FormWork Technologies** — the technology subsidiary (this repo).
- **FormWork Platform** — the product.
- **Network** — contractors, developers, consultants, subcontractors, suppliers.
- **Institutional network** — government, regulators, financial institutions (future).

**Not part of FormWork:**
- **Auction Bid Pro (ABP)** — vehicle auction house app, separate product.
- **WPS Employee Performance Tracker** — HR tool, separate product (though FormWork People may later reuse its ideas).

---

## 3. Current state of the codebase

**Stage 0** (infrastructure), **Stage 1** (multi-stakeholder QA walkthrough), and **Stage 2** (UI/UX fixes for all 3 BLOCKERs, 9 HIGHs, 2 small MEDIUMs) are all **complete and pushed**.

### Stage 0 — Infrastructure (Dec 2025)
- IBM Plex Sans/Serif self-hosted via `@fontsource` — UI renders identically offline, zero Google Fonts requests.
- Offline launcher: `start-formwork-offline.bat` + `scripts/start-formwork-offline.ps1` — skips `docker compose up` if container already running, falls back to SQLite at `demo_offline.sqlite` when Docker Desktop isn't available; pre-flight checks for venv, node_modules, ports 8103/4183.
- Pre-flight checks already existed in `start-formwork.bat`.

### Stage 1 — Multi-stakeholder walkthrough (Dec 17, 2026)
Antigravity Gemini agent walked the platform as 5 roles (Main Contractor, QS, Principal Agent, Subcontractor, fresh Developer), at desktop and mobile viewports. Findings in `docs/pilot-walkthrough-findings.md`:
- **3 BLOCKER**, **9 HIGH**, **6 MEDIUM**, **2 LOW** findings.

### Stage 2 — UI/UX fixes (Dec 28, 2026) — **DONE**
All 3 BLOCKERs fixed:
- **B1** — Project commercial baseline now editable via Project Settings modal (contract sum, retention %, currency, project status)
- **B2** — Developer can create a project as `client` role and invite a `main_contractor`
- **B3** — Principal Agent can close/reopen RFIs after responding

All 9 HIGHs fixed:
- **H1** — Mobile horizontal overflow resolved (min-w-0 on grid/flex ancestors, tables scroll internally)
- **H2** — Legacy commercial records panel hidden from all roles
- **H3** — Notifications respect `action_url` (clickable) + "Mark all read"
- **H4** — Variation rejection now prompts for a reason and displays `rejection_reason`
- **H5** — Re-inviting a pending email no longer silently invalidates the prior link
- **H6** — Subcontractor commercial summary now scoped to their own claims; MC baseline shown separately with a caption
- **H7** — QS can now reject an `under_review` payment application from UI
- **H8** — Retention % visible in project header, in commercial summary, and previewed during certification
- **H9** — Validation errors rendered inline near the form; raw `"Value error,"` prefix stripped

Small MEDIUMs fixed:
- **401 session expiry** — auto-clear token and redirect to login
- **Misleading badge colours** — `ISSUED` = amber, `OPEN` = neutral, `SUBMITTED` = amber, `CERTIFIED`/`APPROVED` = dark green

Verified via screenshots: B1, B3, H2, H3, H6, H8, badge colours, disabled-button hints, and `R 1,25` formatting bug all confirmed fixed.

### What works today
| Area | Status |
|---|---|
| Multi-organisation workspace | ✅ |
| Three-layer RBAC (platform / org / project role) | ✅ |
| Project creation + participant invitations (email link) | ✅ |
| Project settings (contract sum, retention %, currency, status) | ✅ Stage 2 |
| Document register with revisions (Rev 1.0, Current/Superseded, archive/restore) | ✅ |
| RFI lifecycle (open → response → close/reopen) — Main Contractor + Principal Agent | ✅ Stage 2 |
| Instruction register (issue / acknowledge / close) | ✅ |
| Variation register (proposed → submitted → under_review → assessed → approved/rejected → certified) | ✅ |
| Variation rejection reason prompt | ✅ Stage 2 |
| Payment applications + payment certificates (separate records, QS issues certificate) | ✅ |
| QS payment application rejection (under_review → rejected) | ✅ Stage 2 |
| Commercial summary dashboard (role-scoped) | ✅ |
| Action-required banner (clickable + bulk mark read) | ✅ Stage 2 |
| CSV export (commercial register, formula-injection protection) + Print registers | ✅ |
| Outbox events + in-app notifications | ✅ |
| Role-aware UI (MC / QS / Principal Agent / Subcontractor) | ✅ |
| Institutional UI theme (IBM Plex Sans/Serif, navy/slate, dark sidebar + white logo header) | ✅ |
| Self-hosted fonts (offline-safe) | ✅ Stage 0 |
| Offline launcher (SQLite fallback) | ✅ Stage 0 |
| 401 auto-redirect | ✅ Stage 2 |
| Mobile responsive (no page-level horizontal overflow) | ✅ Stage 2 |

### Tests
- Backend: **26 passing** (`python -m pytest -q`) — was 24 before Stage 2; 2 new tests for B2 (developer as client) and B1 (baseline edit) + invitation restrictions
- Frontend: **5 passing** (`npm run test -- --pool=threads --maxWorkers=1`)
- Build: `npm run build` clean
- Lint: `npm run lint` — 0 warnings, 0 errors on 24 files
- Migration: upgrade/downgrade tested on SQLite
- Two Starlette deprecation warnings on `HTTP_422_UNPROCESSABLE_ENTITY` — cosmetic, not blocking

---

## 4. How to run FormWork

### Fastest: double-click the desktop shortcut (`start-formwork Shortcut`)
Or from repo root: `.\start-formwork.bat`
Or PowerShell: `.\scripts\start-formwork.ps1`

### Offline / Docker-fallback: `.\start-formwork-offline.bat`
Same as above but:
- Skips `docker compose up` if `formwork-db-1` is already running
- Falls back to SQLite (`demo_offline.sqlite`) if Docker Desktop is not running
- Pre-flight checks (venv, node_modules, ports)

**Stop:** close the two spawned terminal windows. Postgres can stay running.

### Ports (standardized — do not change without updating CORS + `.env`)
- Backend: **8103**
- Frontend: **4183**
- Postgres: **5432** (Docker container `formwork-db-1`, image `postgres:16-alpine`)

### Manual start (if launchers fail)
**Postgres mode:**
```powershell
cd C:\Users\pitso\OneDrive\Documents\GitHub\formwork
.\venv\Scripts\activate
docker compose up -d db
python -m alembic upgrade head
python -m uvicorn app.main:app --reload --port 8103     # terminal 1
cd frontend; npm run dev                                # terminal 2
```

**SQLite fallback:**
```powershell
cd C:\Users\pitso\OneDrive\Documents\GitHub\formwork
.\venv\Scripts\activate
$env:DATABASE_URL = "sqlite+aiosqlite:///C:/Users/pitso/OneDrive/Documents/GitHub/formwork/demo_offline.sqlite"
python -m alembic upgrade head
python -m scripts.seed_data
python -m uvicorn app.main:app --reload --port 8103
```

### URLs
- App: `http://127.0.0.1:4183`
- API docs (Swagger): `http://127.0.0.1:8103/docs`
- No `/health` route — 404 there is expected.

---

## 5. Seed accounts and demo data

Run `python -m scripts.seed_data` (idempotent) after migrations. Password for all: **`password123`**

| Email | Org role | Project role | Company |
|---|---|---|---|
| `admin@thababosiu.co.ls` | org_admin | main_contractor | Thaba Bosiu Civils |
| `agent@thababosiu.co.ls` | org_member | main_contractor | Thaba Bosiu Civils |
| `qs@mokoena.co.ls` | org_member | quantity_surveyor | Mokoena & Associates QS |
| `architect@pioneer.co.ls` | org_member | principal_agent | Pioneer Architects |
| `foreman@maseruelectrical.co.ls` | org_member | subcontractor | Maseru Electrical Services |

**Project:** Maseru Mall Phase 2 (`MM-P2`)
**Baseline:** Original contract sum **R 18,500,000**, retention **5%**, currency **ZAR**
**Documents (3):** JBCC Principal Building Agreement (signed); Geotechnical Soil Report – Phase 2; Approved Bill of Quantities (BoQ) – QS Certified
**RFIs (2):** "Clarification on foundation depth at Gridline B4"; "Approval for alternate roof truss supplier"
**Instruction:** `SI-001` Foundation depth change at Gridline B4 — status varies by workflow
**Variations:**
- `VO-001` — claimed R 185,000 — status SUBMITTED/ASSESSED (varies after seed re-runs)
- `VO-002` — claimed R 250,000 — assessed R 220,000 — certified R 220,000 — status CERTIFIED
**Payment:** `PA-001` claimed R 3,500,000 → certified R 3,200,000 → retention R 160,000 → certificate `PC-001` CERTIFIED

---

## 6. Architecture map

### Backend (FastAPI, async SQLAlchemy, PostgreSQL)
```
app/
  main.py                    # app assembly, CORS (127.0.0.1:4183 + localhost:4183)
  core/  config.py database.py security.py
  models/                    # base, enums, tenant, user, project, project_membership,
                             # document, document_revision, rfi, outbox_event,
                             # commercial_record (legacy), project_invitation,
                             # instruction, variation, payment_application,
                             # payment_certificate, notification
  schemas/  auth.py projects.py commercial.py
  repositories/  users.py projects.py commercial.py
  services/  project_invitations.py commercial_events.py
  api/  deps.py auth.py projects.py project_access.py project_team.py
        commercial.py commercial_chain.py
  workers/ outbox.py
migrations/versions/
  70d7896d7969_initial_platform_and_documents_schema.py
  202612100001_project_collaboration_and_commercial_workflows.py
  202612160001_governed_commercial_chain.py
scripts/ seed_data.py start-formwork.ps1 start-formwork-offline.ps1
tests/ conftest.py test_models.py test_security.py test_auth_api.py
       test_auth_schemas.py test_projects_api.py test_seed_data.py
       test_commercial_chain_api.py
docs/ current-state-stakeholder-audit.md pilot-walkthrough-findings.md HANDOFF.md
start-formwork.bat start-formwork-offline.bat
.github/copilot-instructions.md
AGENTS.md                    # agent rules — extended Dec 17 with Stage 2 quota rules
```

### Frontend (React + Vite + TS + Tailwind, TanStack Query)
```
frontend/
  vite.config.ts               # port 4183, strictPort, host 127.0.0.1
  .env                         # VITE_API_BASE_URL=http://127.0.0.1:8103
  tailwind.config.js
  src/
    App.tsx
    auth/ AuthContext.tsx context.ts ProtectedRoute.tsx useAuth.ts
    layout/ DashboardLayout.tsx      # dark navy sidebar, white 68px logo header, breadcrumbs
    pages/ LoginPage.tsx RegisterPage.tsx ProjectsPage.tsx
           ProjectDetailPage.tsx InvitationPage.tsx (+ LoginPage.test.tsx)
    components/ StatusBadge.tsx CommercialChainPanel.tsx
    utils/ commercialCsv.ts (+ .test.ts)
    api/ client.ts types.ts          # client.ts has 401 interceptor (Stage 2)
    index.css               # design system: IBM Plex Sans/Serif via @fontsource, navy/slate, sharp corners
```

### Key invariants — do not break
1. **Multi-organisation project model:** `Project` has NO `tenant_id`. `ProjectMembership` (tenant_id + user_id + project_id + role) is the access control. Composite FK ensures a membership cannot pair a user with a different tenant.
2. **Three-layer RBAC:** platform admin → org role (org_admin/org_member) → project role (main_contractor / quantity_surveyor / principal_agent / consultant / subcontractor / client).
3. **Transactional outbox:** every state change writes an `OutboxEvent` in the same transaction. Worker: `python -m app.workers.outbox`.
4. **Distinction preserved:** payment application ≠ payment certificate ≠ money moved.
5. **Documents carry revision history** via `DocumentRevision` (Current vs Superseded).

---

## 7. Git state & cleanup notes

- `venv/` was accidentally committed once and removed; `.gitignore` ignores `venv/`, `.venv/`, `__pycache__/`, `frontend/node_modules/`, `frontend/dist/`, `frontend/.env`, `.env`, `debug.log`.
- **`debug.log` is still tracked** (was committed before .gitignore was added). If not already untracked, do once:
  ```powershell
  git rm --cached debug.log
  git commit -m "chore: untrack debug.log now that it is gitignored"
  git push origin main
  ```
- Stage 1 walkthrough left a disposable org/project in local Postgres (`DevCo …` / `Audit Project …`). Harmless; doesn't affect Maseru Mall or seed idempotency. Delete via SQL/UI later if desired.

---

## 8. Known small issues (post-Stage 2)

### Fixed in Stage 2 (do not re-raise)
- VO-001 `R 1,25` formatting bug
- Subcontractor summary mixing R 18.5M baseline with R 0.00 own certified
- Retention % hidden
- Badge colours misleading
- 401 mid-session not redirecting
- Validation errors rendered off-screen with raw `"Value error,"` prefix
- QS unable to reject under_review payment application
- Variation rejection hardcoded reason
- Re-inviting pending email silently invalidated prior link
- Developer locked as main_contractor (could not invite MC)
- Principal Agent unable to close RFIs
- Legacy commercial records panel visible to all roles
- Notifications ignoring `action_url`
- Mobile horizontal overflow

### Remaining deferred
- **MEDIUM:**
  - `org_admin` has no org-level member management UI (only project-level team)
  - Revisiting an accepted/invalidated invitation link → generic "Invitation unavailable"
- **LOW:**
  - Disabled "Close RFI" tooltip (partially addressed — shows "Respond first to close" now)
  - Seeded document URLs point to `https://example.com/...` (dead links)

### Environment quirks to know
- **Port 8103 zombie socket** — sometimes a killed uvicorn leaves a stale `LISTENING` entry that `taskkill` cannot clear (`The process not found` even though `netstat -ano` shows the PID). Only reliable fix is **reboot**. Do not waste time with `taskkill` loops.
- **Docker Desktop WSL backend** — after `wsl --shutdown`, Docker Desktop needs a full quit + reopen to restore `dockerDesktopLinuxEngine` named pipe. Verify with `docker info` (must show `Server:` block). If it still fails after one clean restart, use the SQLite fallback (`demo_offline.sqlite`) — same app, different DB.
- **Python 3.14 on PATH** — a global 3.14 is installed and will be picked up if you forget to activate the venv. Always `.\venv\Scripts\activate` first, confirm `(venv)` shows in the prompt. Alembic/seed/pytest that run under global 3.14 will fail or install to the wrong location.
- **Role column width** — `project_memberships.role` was `varchar(15)` and `quantity_surveyor` (17 chars) failed on seed. Fix on any fresh DB if it recurs:
  ```sql
  ALTER TABLE project_memberships ALTER COLUMN role TYPE VARCHAR(32);
  ALTER TABLE IF EXISTS project_invitations ALTER COLUMN role TYPE VARCHAR(32);
  ALTER TABLE IF EXISTS users ALTER COLUMN role TYPE VARCHAR(32);
  ```
  via `docker exec -i formwork-db-1 psql -U formwork -d formwork_db -c "..."`

---

## 9. Environment & tooling notes

- **Python:** always use the 3.12 venv at `…\formwork\venv`.
- **Docker Desktop** must be running before Postgres-mode launcher. Verify with `docker info`.
- **Postgres container:** `formwork-db-1` (user `formwork`, password `formwork`, db `formwork_db`).
- **OneDrive path** works fine.
- **Quota windows (as of Dec 28, 2026):**
  - **GitHub Copilot:** reached monthly limit Dec 16 — resets **Jan 1, 2027 at 2:00 AM**.
  - **Antigravity (Gemini agent):** reached individual quota twice (Dec 17 and Dec 28) — next reset ~**Jan 4, 2027**.
  - **Pi + DeepSeek:** Pi installed and working (`pi -ne`), but DeepSeek balance is $0 (`402 Insufficient Balance`). Top up $2–$5 if you want to use it before Antigravity/Copilot reset.
  - **Alternatives available:** Claude Pro (OAuth or API key), Cursor, DeepSeek web chat (free), ChatGPT web chat.
- **No `/health` route** exists — 404 there is normal.

---

## 10. The 11 capabilities (long-term roadmap)

| # | Capability | Phase | Built? |
|---|---|---|---|
| 1 | **Projects** | 1 | ✅ MVP + Stage 2 settings |
| 2 | **Documents** (registers, revisions, RFIs, instructions) | 1 | ✅ MVP + Stage 2 PA-close RFI |
| 3 | **Commercial** (variations, payment applications, certificates) | 1 | ✅ MVP + Stage 2 QS-reject, retention visible |
| 4 | Opportunities (tenders, prequalification, bids) | 2 | ❌ Stage 3 |
| 5 | People (workforce, certifications, timesheets) | 2 | ❌ Stage 3 |
| 6 | Site (daily diaries, HSE, snags) | 2 | ❌ Stage 3 |
| 7 | Procurement (sourcing, POs, deliveries) | 3 | ❌ Stage 3 |
| 8 | Finance (cash flow, retention, accounting integrations) | 3 | ❌ |
| 9 | Network (verified subcontractor/supplier directory) | 4 | ❌ |
| 10 | Insights (benchmarks, industry intelligence) | 4 | ❌ |
| 11 | Oversight (government monitoring, compliance) | 5 | ❌ |

**Current stage:** Stages 0, 1, 2 complete. Next stage is **Stage 3 — the four Phase 2 modules** (People, Site, Procurement, Opportunities), ordered by pilot feedback.

---

## 11. What's NEXT (do this before any more coding)

**Immediate priority: pilot meetings with 3 Main Contractors using the Stage 2 build.**

The app is now "functional enough" for a real demo. The 3 blockers that stopped pilot adoption in Stage 1 are fixed. The next conversation with a contractor should determine which Phase 2 module gets built first.

Demo script:
1. Log in as **Main Contractor** (`admin@thababosiu.co.ls`) → show Project Settings, commercial summary, instructions, variations, payment certificates, team management.
2. Log in as **QS** (`qs@mokoena.co.ls`) → show assess variation, reject payment application, certify, retention visibility.
3. Log in as **Principal Agent** (`architect@pioneer.co.ls`) → show respond to RFI, close RFI.
4. Log in as **Subcontractor** (`foreman@maseruelectrical.co.ls`) → show acknowledge instruction, propose variation, submit payment application, scoped view.
5. Ask: *"What must FormWork do before you would run your next live project on it?"*

**Target pilot partner profile:** medium-sized main contractor, several active projects, multiple subcontractors, a QS involved, an identifiable commercial/project administrator.

---

## 12. Stage 3 — deferred build items (do NOT build until pilot feedback comes in)

The stakeholder audit (`docs/current-state-stakeholder-audit.md`) and the pilot walkthrough findings both list these. They are all **Stage 3**, to be prioritized by what pilot contractors actually say.

| Item | Status | Notes |
|---|---|---|
| **People** (workforce, certifications, timesheets) | Build Stage 3 | Foundational for Site; likely first |
| **Site** (daily diaries, HSE incidents, snags) | Build Stage 3 | Reuses People worker references |
| **Procurement** (POs, deliveries, sourcing) | Build Stage 3 | Independent; can go third |
| **Opportunities** (tenders, prequalification, bids) | Build Stage 3 | Workspace-level, not project-scoped — nav item, not ProjectDetailPage |
| **File uploads (S3 / Supabase Storage)** | Deferred | Currently URLs only; pull forward if pilot demands |
| **Payment certificate PDF generation** | Deferred | JBCC format; needs QS input |
| **Programme / milestones + JBCC-specific contract fields** | Deferred | Needs QS input |
| **Notifications UI polish** | Deferred | Stage 2 covered the important parts |

**Best window to start bulk Stage 3 work:** after Jan 1 (Copilot resets) and after pilot feedback is in hand. **Or** after Jan 4 (Antigravity resets) — Antigravity is best for browser-verified multi-module work.

---

## 13. Decisions already made — do NOT re-litigate

1. **FormWork is a web app, not a desktop app.** WPS and LITIGA were desktop; FormWork is a multi-organisation network product. Subcontractors will not install `.exe` files to answer an RFI; government IT will not allow custom installs. A **PWA** or **Tauri wrapper** is a *later* possibility, not now.
2. **Auction Bid Pro (ABP) is NOT part of FormWork.**
3. **Multi-organisation project model** (no `tenant_id` on projects; `ProjectMembership` links user + tenant + project + role).
4. **Commercial chain is the wedge.** Do not add generic modules before the chain is proven.
5. **Do not promise dispute elimination or guaranteed payment.** Promise traceability, visibility, documentation.
6. **Lesotho first, South Africa second.** Government oversight is Phase 5.
7. **Agentic multiplier is ~1.7×, not 10×.**
8. **Row-level tenancy with RLS backstop** is the intended model for scale; **project membership** is the current enforcement.
9. **Tiered tenancy (Starter → Enterprise)** is architecture to support; only implement tiers as customers demand.
10. **Pilot meetings come before more coding.**
11. **Read docs/pilot-feedback.md** for up to date context on pilot feedback
---

## 14. Repository docs (current state)

**In repo:**
- `README.md` — setup + API outline
- `docs/current-state-stakeholder-audit.md` — pre-Stage-2 gap analysis (still valid reference for Stage 3)
- `docs/pilot-walkthrough-findings.md` — Stage 1 QA findings (contains the 3 BLOCKER / 9 HIGH / 6 MEDIUM / 2 LOW list; Stage 2 has now addressed BLOCKERs, HIGHs, and 2 MEDIUMs — update this file's status if you re-run)
- `docs/HANDOFF.md` — this file
- `AGENTS.md` — agent rules (architecture invariants + Stage 2 quota rules)
- `.github/copilot-instructions.md` — Copilot-specific rules
- `frontend/README.md`

**Produced in chat but may need saving into `/docs` if not yet saved:**
- FormWork Context Document v2.1 (full strategy + corporate structure)
- 13-slide Stakeholder Presentation + speaker notes
- Executive Summary (pitch)
- Master Project Scope (11 capabilities, roadmap)
- Stakeholder Requirements Assessment (7 stakeholders)
- Customer Discovery Kit
- GitHub/social copy
- Government concept note (one-pager)

---

## 15. First-message prompt for a new AI session

Copy this block when starting fresh:

```
You are continuing work on FormWork Technologies — a multi-organisation
construction platform for Southern Africa. Read the attached HANDOFF.md
in full before doing anything.

Context in one line: FormWork is the system of record for construction
projects and their commercial relationships; Stages 0, 1, 2 are complete
(infrastructure, QA walkthrough, UI/UX fixes) — 26 backend tests + 5
frontend tests pass, seeded with "Maseru Mall Phase 2", running locally
on backend :8103 / frontend :4183. Launcher: start-formwork.bat (or
start-formwork-offline.bat for SQLite fallback).

Current phase: PILOT MEETINGS + STAGE 3. Stage 2 blockers and highs are
fixed and verified. Next build work is Stage 3 modules:
People, Site, Procurement, Opportunities — ordered by pilot feedback.

Do not re-litigate the "Decisions already made" section — they are settled.

Latest commits on origin/main:
  5539653 fix(frontend): Stage 2 UX blockers/highs, mobile overflow, error handling
  8661b3e fix(backend): Stage 2 blockers and RBAC/invitation fixes
  8fd48bb docs: add Stage 1 multi-stakeholder walkthrough findings

Repo: https://github.com/pitsoarnold/formwork-platform

When I ask for something, check the handoff first and work within its
constraints. If anything conflicts with the handoff, flag it before coding.
```

---

**End of handoff. Update this file whenever a decision changes or a build is completed.**

---

