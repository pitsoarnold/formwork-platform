# FORMWORK — SESSION HANDOFF

**Handoff date:** December 17, 2026
**Repo:** `C:\Users\pitso\OneDrive\Documents\GitHub\formwork`
**Remote:** `https://github.com/pitsoarnold/formwork-platform`
**Last known commit:** `c16b8c1` — *chore: standardize ports to 8103/4183 and fix commercial role column length* (launcher files may be in a follow-up commit — check `git log -1`)
**Branch:** `main`
**Parent company:** Trident Development Group
**Product:** FormWork Technologies

---

## 0. How to use this file

Paste **Sections 0–6** into a new AI session as the opening message. Sections 7+ are reference — paste them only if the AI asks, or when working on that specific area.

---

## 1. What FormWork is (60-second version)

**FormWork is the system of record for construction projects and their commercial relationships in Southern Africa.**

It is a **multi-organisation web platform** (not desktop) that connects the Developer, Main Contractor, Quantity Surveyor, Architect/Engineer, and Subcontractors in one secure workspace. It tracks the **commercial chain** end-to-end:

> Document → RFI → Instruction → Variation → Assessment → Payment Application → Payment Certificate → Payment Tracking

The problem it solves: construction projects in Southern Africa run on WhatsApp, Excel, and paper; the commercial chain breaks between instruction and payment, causing disputes and 60–120 day payment delays. FormWork provides the traceable, auditable record.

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

Stage 1 MVP + governed commercial chain are **built, tested, seeded, and running**.

### What works today
| Area | Status |
|---|---|
| Multi-organisation workspace | ✅ |
| Three-layer RBAC (platform / org / project role) | ✅ |
| Project creation + participant invitations (email link) | ✅ |
| Document register with revisions (Rev 1.0, Current/Superseded, archive/restore) | ✅ |
| RFI lifecycle (open → response → close) | ✅ |
| Instruction register (issue / acknowledge / close) | ✅ |
| Variation register (proposed → submitted → under_review → assessed → approved/rejected → certified) | ✅ |
| Payment applications + payment certificates (separate records, QS issues certificate) | ✅ |
| Commercial summary dashboard (contract sum, approved/pending variations, revised, certified, retention) | ✅ |
| Action-required banner (role-aware outstanding items) | ✅ |
| CSV export (commercial register, with formula-injection protection) + Print registers | ✅ |
| Outbox events + in-app notifications | ✅ |
| Role-aware UI (Main Contractor / QS / Principal Agent / Subcontractor see different actions) | ✅ |
| Institutional UI theme (IBM Plex Sans/Serif, navy/slate, dark sidebar + white logo header) | ✅ |
| Single-command / double-click launcher | ✅ |

### Tests
- Backend: **24 passing** (`python -m pytest -q`)
- Frontend: **5 passing** (`npm run test -- --pool=threads --maxWorkers=1`)
- Build, lint, migration upgrade/downgrade tested.

---

## 4. How to run FormWork

### Fastest: double-click the desktop shortcut (`start-formwork Shortcut`)
Or from repo root: `.\start-formwork.bat`
Or PowerShell: `.\scripts\start-formwork.ps1`

The launcher:
1. Checks Docker Desktop is running
2. Activates `venv`
3. Starts Postgres via Docker Compose and waits for `pg_isready`
4. Runs `alembic upgrade head`
5. Spawns backend on `127.0.0.1:8103`
6. Spawns frontend on `127.0.0.1:4183`
7. Opens the browser

**Stop:** close the two spawned terminal windows. Postgres can stay running.

### Ports (standardized — do not change without updating CORS + `.env`)
- Backend: **8103**
- Frontend: **4183**
- Postgres: **5432** (Docker container `formwork-db-1`, image `postgres:16-alpine`)

### Manual start (if the launcher fails)
```powershell
cd C:\Users\pitso\OneDrive\Documents\GitHub\formwork
.\venv\Scripts\activate
docker compose up -d db
python -m alembic upgrade head
python -m uvicorn app.main:app --reload --port 8103     # terminal 1
cd frontend; npm run dev                                # terminal 2
```

### URLs
- App: `http://127.0.0.1:4183`
- API docs (Swagger): `http://127.0.0.1:8103/docs`
- There is **no `/health` route** — 404 there is expected.

---

## 5. Seed accounts and demo data

Run `python -m scripts.seed_data` (idempotent) after migrations. Password for all accounts: **`password123`**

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
**Instruction:** `SI-001` Foundation depth change at Gridline B4 — ACKNOWLEDGED
**Variations:**
- `VO-001` — claimed R 185,000 — status ASSESSED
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
scripts/ seed_data.py start-formwork.ps1
tests/ conftest.py test_models.py test_security.py test_auth_api.py
       test_auth_schemas.py test_projects_api.py test_seed_data.py
       test_commercial_chain_api.py
docs/ current-state-stakeholder-audit.md
.github/copilot-instructions.md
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
    api/ client.ts types.ts
    index.css               # design system: IBM Plex Sans/Serif, navy/slate, sharp corners
```

### Key invariants — do not break
1. **Multi-organisation project model:** `Project` has NO `tenant_id`. `ProjectMembership` (tenant_id + user_id + project_id + role) is the access control. Tenant-consistent composite FK ensures a membership cannot pair a user with a different tenant.
2. **Three-layer RBAC:** platform admin → org role (org_admin/org_member) → project role (main_contractor / quantity_surveyor / principal_agent / consultant / subcontractor / client).
3. **Transactional outbox:** every state change (RFI, instruction, variation, application, certificate, invitation) writes an `OutboxEvent` in the same transaction. Worker: `python -m app.workers.outbox`.
4. **Distinction preserved:** payment application ≠ payment certificate ≠ money moved. Application submitted by contractor; certificate issued by QS; FormWork tracks status only.
5. **Documents carry revision history** via `DocumentRevision` (Current vs Superseded).

---

## 7. Git state & cleanup notes

- Remote: `https://github.com/pitsoarnold/formwork-platform` (branch `main`)
- `venv/` was accidentally committed once and **removed**; `.gitignore` now ignores `venv/`, `.venv/`, `__pycache__/`, `frontend/node_modules/`, `frontend/dist/`, `frontend/.env`, `.env`.
- `debug.log` in repo root occasionally shows as modified — consider adding to `.gitignore` if not already.
- Launcher files `start-formwork.bat` and `scripts/start-formwork.ps1` may need committing if not already in `c16b8c1` — check `git status` and `git log -1`.

---

## 8. Known small issues (not blocking the pilot)

1. **VO-001 assessed amount renders as `R 1,25`** in the UI (should be `R 185,000`-style or `—`). Investigate `scripts/seed_data.py` (VO-001 assessed amount) and the currency formatter / table column in `CommercialChainPanel.tsx`. Likely a seeding or formatting bug, not a data-model bug.
2. **Subcontractor commercial summary labels:** the subcontractor sees the main-contract baseline (R18.5M) alongside zeros for their own approved/certified. Consider relabelling for that role (e.g. "Main Contract Baseline" vs "Your Certified to Date") — UX polish, not a bug.
3. **Role column width (already fixed):** `project_memberships.role` was originally `varchar(15)` and `quantity_surveyor` (17 chars) failed on seed. If a fresh database ever hits `value too long for type character varying(15)`, run:
   ```sql
   ALTER TABLE project_memberships ALTER COLUMN role TYPE VARCHAR(32);
   ALTER TABLE IF EXISTS project_invitations ALTER COLUMN role TYPE VARCHAR(32);
   ALTER TABLE IF EXISTS users ALTER COLUMN role TYPE VARCHAR(32);
   ```
   via `docker exec -i formwork-db-1 psql -U formwork -d formwork_db -c "..."`

---

## 9. Environment & tooling notes

- **Python:** always use the **3.12 venv** at `…\formwork\venv`. A global **Python 3.14** is on PATH and will be picked up by accident if you forget to activate the venv — this caused several errors (Alembic / seed running against 3.14 globals). Always `.\venv\Scripts\activate` first and confirm prompt shows `(venv)`.
- **Docker Desktop** must be running before the launcher. If `docker` is "not recognized", close and reopen VS Code (PATH refresh).
- **Postgres** container: `formwork-db-1` (user `formwork`, password `formwork`, db `formwork_db`).
- **OneDrive path** works fine.
- **Copilot credits:** hit monthly limit on Dec 16, 2026 — **resets Jan 1, 2027 at 2:00 AM**. Alternatives available: Claude, ChatGPT, Cursor, DeepSeek. User was considering upgrading Cursor and Claude Pro.
- No `/health` route exists — 404 there is normal.

---

## 10. The 11 capabilities (long-term roadmap — not all built)

| # | Capability | Phase | Built? |
|---|---|---|---|
| 1 | **Projects** | 1 | ✅ MVP |
| 2 | **Documents** (registers, revisions, RFIs, instructions) | 1 | ✅ MVP |
| 3 | **Commercial** (variations, payment applications, certificates) | 1 | ✅ MVP (governed chain) |
| 4 | Opportunities (tenders, prequalification, bids) | 2 | ❌ |
| 5 | People (workforce, certifications, timesheets) | 2 | ❌ |
| 6 | Site (daily diaries, HSE, snags) | 2 | ❌ |
| 7 | Procurement (sourcing, POs, deliveries) | 3 | ❌ |
| 8 | Finance (cash flow, retention, accounting integrations) | 3 | ❌ |
| 9 | Network (verified subcontractor/supplier directory) | 4 | ❌ |
| 10 | Insights (benchmarks, industry intelligence) | 4 | ❌ |
| 11 | Oversight (government monitoring, compliance) | 5 | ❌ |

**Current stage:** Stage 1 complete. **Next stage is NOT coding — it's pilot meetings.**

---

## 11. What's NEXT (do this before any more coding)

The user has a 13-slide stakeholder presentation, an executive summary, a full project-scope doc, and a stakeholder requirements assessment (all produced in prior sessions; may live in chat history or user's folders — the repo itself has `docs/current-state-stakeholder-audit.md`).

**Immediate priority: run pilot meetings with 3 Main Contractors.**

Demo script:
1. Log in as **Main Contractor** → show commercial summary, instructions, variations, payment certificates, team management.
2. Log in as **QS** → show assess variation, certify, RFI response, no issue-instruction rights.
3. Log in as **Subcontractor** → show acknowledge instruction, propose variation, submit payment application, restricted view.
4. End with the question: *"What must FormWork do before you would run your next live project on it?"*

**Target pilot partner profile:** medium-sized main contractor, several active projects, multiple subcontractors, a QS involved, an identifiable commercial/project administrator.

---

## 12. Deferred build items (do NOT build until pilot feedback comes in)

The stakeholder audit (`docs/current-state-stakeholder-audit.md`) and prior assessment listed these. They are all **Stage 2/3**, to be prioritized by what pilot contractors actually say, not by my prior ordering:

1. **Audit report items** — re-read `docs/current-state-stakeholder-audit.md` after each pilot; its priorities will reorder.
2. **Programme / milestones + more JBCC-specific contract fields** — wait for QS input on which fields matter (retention %, penalties, contingency sums, contract type).
3. **Payment certificate PDF generation** — wait for QS input on layout; JBCC certificates have a specific format.
4. **File uploads (S3 / Supabase Storage) instead of URL links** — *the one item that might be pull-forward-able* if a pilot contractor needs to attach photos/scans in the first meeting.
5. **Notifications UI polish** — cosmetic; zero urgency.

**Suggested default if pilot feedback is ambiguous after 3 meetings:** pull forward **#4 (file uploads)** — broadest value, least guesswork.

**Best window to start bulk Stage 2 work:** Jan 1–8, 2027 (after Copilot resets and after pilot feedback is in hand).

---

## 13. Decisions already made — do NOT re-litigate

1. **FormWork is a web app, not a desktop app.** WPS and LITIGA were desktop; FormWork is a multi-organisation network product. Subcontractors will not install `.exe` files to answer an RFI; government IT will not allow custom installs. A **PWA** or **Tauri wrapper** is a *later* possibility, not now.
2. **Auction Bid Pro (ABP) is NOT part of FormWork.** Vehicle auction house product, different industry.
3. **Multi-organisation project model** (no `tenant_id` on projects; `ProjectMembership` links user + tenant + project + role). Do not "simplify" back to tenant-per-record.
4. **Commercial chain is the wedge.** Do not add generic modules before the chain is proven.
5. **Do not promise dispute elimination or guaranteed payment.** Promise traceability, visibility, documentation.
6. **Lesotho first, South Africa second.** Government oversight is Phase 5; write the concept note but do not sell it as a current capability.
7. **Agentic multiplier is ~1.7×, not 10×.** Don't over-plan timelines.
8. **Row-level tenancy with RLS backstop** is the intended model for scale; **project membership** is the current enforcement.
9. **Tiered tenancy (Starter shared schema → Enterprise dedicated DB)** is architecture to support; only implement tiers as customers demand them.
10. **Pilot meetings come before more coding.** Every hour coding Stage 2 before pilot feedback is coded against assumptions.

---

## 14. Repository docs (existing or to be saved)

**Already in repo:**
- `README.md` — setup + API outline
- `docs/current-state-stakeholder-audit.md` — pre-pilot gap analysis
- `frontend/README.md`
- `.github/copilot-instructions.md` — agent rules (architecture invariants)

**Produced in chat but may need saving into `/docs`** (if not yet saved):
- FormWork Context Document v2.1 (the full strategy + corporate structure + 11 capabilities)
- 13-slide Stakeholder Presentation + speaker notes
- Executive Summary (pitch)
- Master Project Scope (11 capabilities, roadmap)
- Stakeholder Requirements Assessment (7 stakeholders)
- Customer Discovery Kit
- GitHub/social copy
- Government concept note (one-pager)

If any of these are missing from the repo, ask the user for them — they exist in earlier chat sessions or the user's folders.

---

## 15. First-message prompt for a new AI session

Copy this block when starting fresh:

```
You are continuing work on FormWork Technologies — a multi-organisation
construction platform for Southern Africa. Read the attached HANDOFF.md
in full before doing anything.

Context in one line: FormWork is the system of record for construction
projects and their commercial relationships; Stage 1 MVP + governed
commercial chain are built, tested (24 backend, 5 frontend), seeded with
"Maseru Mall Phase 2", and running locally on backend :8103 / frontend :4183.
The launcher is start-formwork.bat.

Current phase: PILOT MEETINGS. Do not propose new build work unless I
explicitly say the pilot has been run and I have feedback.

Do not re-litigate the "Decisions already made" section — they are settled.

Repo: https://github.com/pitsoarnold/formwork-platform

When I ask for something, check the handoff first and work within its
constraints. If anything conflicts with the handoff, flag it before coding.
```

---

**End of handoff. Update this file whenever a decision changes or a build is completed.**
