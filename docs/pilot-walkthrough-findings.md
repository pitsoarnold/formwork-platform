# FormWork Pilot Walkthrough Findings (Stage 1 QA)

**Date:** December 17, 2026  
**Environment:** Local stack (`http://127.0.0.1:4183` frontend, `http://127.0.0.1:8103` backend, PostgreSQL `formwork-db-1`), walked via headless Chromium (Playwright) at desktop (`1280×800`) and mobile (`375×812` / `360×740`) viewports, cross-checked against API RBAC/schemas.  
**Seeded baseline:** *Maseru Mall Phase 2* (`MM-P2`, Original Contract Sum `R 18,500,000.00`, Retention `5%`, `ZAR`).

---

## Summary by Severity

| Severity | Count | Summary |
|---|---|---|
| **BLOCKER** | 3 | Project commercial baseline uneditable after/at creation; Developer project creation locks creator as `main_contractor` and blocks inviting a Main Contractor; Principal Agent blocked from closing RFIs |
| **HIGH** | 9 | Mobile horizontal overflow (`360px`/`375px`); legacy commercial form confusing all roles; Payment Application has no UI Reject button; Variation rejection hardcodes generic reason; re-inviting pending email silently invalidates prior link; Subcontractor sees R 18.5M MC baseline alongside R 0.00 own certified; `action_url` notifications not clickable; project retention % hidden; off-screen error banners + raw `"Value error, "` prefix |
| **MEDIUM** | 6 | No 401 session-expiry redirect; misleading badge colors (`ISSUED` green, `OPEN` red); no hint on disabled `"Save proposal"`; no `"Awaiting QS"` status hint for PA; `org_admin` has no org member management UI; revisiting accepted/invalidated invite link lacks clear recovery |
| **LOW** | 2 | Disabled `"Close RFI"` lacks tooltip/hint; seeded document URLs point to `https://example.com/...` |

---

## Cross-Cutting Findings (All Roles)

1. **[HIGH] Horizontal page overflow on mobile viewports (`360px` and `375px`)**  
   - **Observed:** On `/projects` (`360×740`), `scrollWidth` is `641–646px` (vs `360px` viewport). On `/projects/:id` (`375×812`), `scrollWidth` is `549–707px` (vs `375px` viewport). Tables with `min-w-[690px]` and `min-w-[720px]` expand grid/flex ancestors lacking `min-w-0` instead of scrolling cleanly inside their `overflow-x-auto` container.  
   - **Reproduction:** Log in as any role, resize browser to `375×812` on Maseru Mall Phase 2 (or `360×740` on `/projects`), and scroll horizontally—the entire page overflows right.

2. **[HIGH] Legacy commercial records panel visible to all roles**  
   - **Observed:** `<details>Legacy commercial records (pre-governed workflow)</details>` appears on `ProjectDetailPage` for all roles (`main_contractor`, `quantity_surveyor`, `principal_agent`, `subcontractor`), stating *"No commercial records yet. Start with a project instruction."* right below the active governed Commercial Chain, and renders a duplicate Variation/Payment form with permanently disabled `"Add variation"` buttons for non-MC roles.  
   - **Reproduction:** Open Maseru Mall Phase 2 as any role and expand `"Legacy commercial records (pre-governed workflow)"`.

3. **[HIGH] "Action required" notifications ignore `action_url` and lack bulk dismiss**  
   - **Observed:** Backend persists `action_url` (e.g., `/projects/{id}?tab=variations`), but `CommercialChainPanel` renders notifications as plain text with only `"Mark read"` (`notification_links: []`) and no click-to-jump or `"Mark all read"`.  
   - **Reproduction:** Log in as `admin@thababosiu.co.ls` or `foreman@maseruelectrical.co.ls` on Maseru Mall Phase 2 and click a notification title expecting to scroll/jump to the item.

4. **[MEDIUM] No automatic handling when JWT expires (401 mid-session)**  
   - **Observed:** `frontend/src/api/client.ts` has no 401 response interceptor. After the 30-minute JWT expiry, mutations fail with raw `"Request failed with status code 401"` instead of clearing the token and redirecting to `/login`.  
   - **Reproduction:** Clear/corrupt `formwork_access_token` in `localStorage` while viewing a project and submit any action.

5. **[MEDIUM] Misleading status badge colors across registers**  
   - **Observed:** `CommercialChainPanel` colors `ISSUED` instructions green (`bg-green-900`, identical to `CERTIFIED` and `APPROVED`), even though an `ISSUED` instruction requires acknowledgement; `StatusBadge` styles `.status-badge-open` as red (`bg-red-900`) for normal open RFIs and lacks badge rules for `under_review`, `assessed`, `certified`, `paid_tracked`, `disputed`.  
   - **Reproduction:** Open Maseru Mall Phase 2 and compare `SI-001` (`ISSUED`, green) with `VO-002` (`CERTIFIED`, green) and open RFIs (`OPEN`, red).

---

## 1. Main Contractor (`admin@thababosiu.co.ls`, `org_admin`)

- **[BLOCKER] Cannot set or edit project commercial baseline (`original_contract_sum`, `retention_percentage`, `currency`) or project `status` in the UI**  
  - **Observed:** `"Create a project"` modal only asks for `name` and `reference` (defaulting contract sum to `R 0.00`, retention to `0%`, currency to `ZAR`), and `ProjectDetailPage` has no edit/settings action (`has_project_edit_button: 0`). A live contractor cannot enter a contract sum, set JBCC retention %, or transition a project from `draft`/`active`/`completed`/`archived` via the UI.  
  - **Reproduction:** Click `"New project"` as `admin@thababosiu.co.ls`, create a project, open it, and attempt to configure its contract sum or retention %.

- **[HIGH] Variation rejection hardcodes a generic reason without prompting the reviewer**  
  - **Observed:** Clicking `"Reject"` on an `assessed` variation immediately sends `"Rejected following commercial review."` (`CommercialChainPanel.tsx:757`) with no reason field, and rejected variations never display `rejection_reason` in the table.  
  - **Reproduction:** View an `assessed` variation as `admin@thababosiu.co.ls` and click `"Reject"`—it submits immediately with no reason input.

- **[HIGH] Re-inviting a pending email silently invalidates the first invitation link**  
  - **Observed:** Submitting `"Create invitation link"` again for an email with a pending invite overwrites `token_hash` on the backend without warning the contractor (`duplicate_invite_rotated_token: true`), silently breaking the link already shared with the recipient.  
  - **Reproduction:** Invite `qs@mokoena.co.ls`, copy link #1, invite `qs@mokoena.co.ls` again, then open link #1 -> `"Invitation unavailable"`.

- **[MEDIUM] No org-level user management UI for `org_admin`**  
  - **Observed:** `admin@thababosiu.co.ls` has `role: "org_admin"`, yet there is no UI to view or invite colleagues within Thaba Bosiu Civils (e.g., `agent@thababosiu.co.ls`).  
  - **Reproduction:** Log in as `admin@thababosiu.co.ls` and inspect the sidebar and `/projects` page for any organization team management link.

- **[MEDIUM] Disabled `"Save proposal"` gives no explanation when no source instruction/RFI is selected**  
  - **Observed:** On a fresh project with 0 instructions and 0 RFIs (or before selecting `"Related instruction or RFI"`), `"Save proposal"` stays disabled with no hint explaining that a linked instruction or RFI is required first.  
  - **Reproduction:** Open a new project, fill Variation Number, Title, Claimed Amount, and Description without selecting a source record, and observe `"Save proposal"` remains disabled with no message.

- **[LOW] Disabled `"Close RFI"` gives no explanation before a response exists**  
  - **Observed:** On open RFIs without a response, `"Close RFI"` is rendered disabled with no tooltip or hint explaining that a response is required first.  
  - **Reproduction:** Open Maseru Mall Phase 2 as `admin@thababosiu.co.ls` and hover over `"Close RFI"` on an unanswered RFI.

---

## 2. Quantity Surveyor (`qs@mokoena.co.ls`)

- **[HIGH] No UI way for QS to reject an `under_review` Payment Application**  
  - **Observed:** Backend `PATCH /payment-applications/{id}` explicitly allows `(under_review -> rejected)` by the QS, but `CommercialChainPanel.tsx` only renders `"Certify"` (no `"Reject"` button) once an application is `under_review`. A non-compliant claim cannot be rejected in the UI.  
  - **Reproduction:** Log in as `qs@mokoena.co.ls`, click `"Begin review"` on a submitted payment application, and look for a `"Reject"` action.

- **[HIGH] Contract retention percentage (`5%`) is hidden everywhere in the UI**  
  - **Observed:** `ProjectDetailPage` never shows `retention_percentage` (`5.00%`) or `currency`, and the QS certification inline form gives no preview of calculated retention nor an optional retention override input (even though backend supports `retention_amount`).  
  - **Reproduction:** Log in as `qs@mokoena.co.ls` on Maseru Mall Phase 2 and try to confirm the project's retention rate before certifying a payment application.

- **[HIGH] Cramped inline table forms with unlabeled inputs for Variation Assessment and Payment Certification**  
  - **Observed:** Clicking `"Begin assessment"` or `"Begin review"` reveals tiny `w-28` inputs inside the table Action cell without visible labels, currency prefixes, or guidance (`VO-001` assessment has no placeholder/currency hint; Payment Certification hides `Certificate no.` and amount inside narrow horizontal inputs).  
  - **Reproduction:** Log in as `qs@mokoena.co.ls` on Maseru Mall Phase 2, click `"Begin assessment"` on `VO-001`, and inspect the Action column.

- **[MEDIUM] Legacy `"Commercial workflow"` form renders a broken Variation/Payment form for QS**  
  - **Observed:** Expanding `"Legacy commercial records"` as QS displays a form to add a Variation or Payment Application with `"Create the required earlier stage..."` and a disabled `"Add variation"` button, even though the QS does not originate variations or payment applications.  
  - **Reproduction:** Log in as `qs@mokoena.co.ls`, open Maseru Mall Phase 2, and expand `"Legacy commercial records"`.

- **[LOW] Seeded document URLs point to `https://example.com/...` dead links**  
  - **Observed:** Clicking `"Open Approved Bill of Quantities (BoQ) - QS Certified"` opens `https://example.com/...` (non-existent file).  
  - **Reproduction:** Click any document `"Open ..."` icon on Maseru Mall Phase 2.

---

## 3. Principal Agent (`architect@pioneer.co.ls`)

- **[BLOCKER] Principal Agent cannot close or reopen an RFI after responding**  
  - **Observed:** `ProjectDetailPage.tsx:1149` restricts `"Close RFI"` to `isMainContractor`, and backend `app/api/projects.py:555` returns `403 ("Only the main contractor can change RFI status")`. On live Southern African / JBCC projects, the Principal Agent administers and closes RFIs once answered.  
  - **Reproduction:** Log in as `architect@pioneer.co.ls`, submit a response to an open RFI, and attempt to close it—no `"Close RFI"` button appears (`pa_sees_close_rfi_after_respond: 0`).

- **[HIGH] Principal Agent variation rejection also lacks a custom reason input**  
  - **Observed:** Same as Main Contractor: clicking `"Reject"` on an `assessed` variation immediately fires a hardcoded string without letting the Principal Agent state technical/contractual grounds.  
  - **Reproduction:** Log in as `architect@pioneer.co.ls`, view an `assessed` variation, and click `"Reject"`.

- **[MEDIUM] No status guidance on variations awaiting QS assessment**  
  - **Observed:** On Maseru Mall Phase 2, `VO-001` (`SUBMITTED`) shows a completely blank Action cell to the Principal Agent with no indicator that it is awaiting QS review/assessment before Principal Agent approval.  
  - **Reproduction:** Log in as `architect@pioneer.co.ls` on Maseru Mall Phase 2 and inspect the Action column for `VO-001`.

---

## 4. Subcontractor (`foreman@maseruelectrical.co.ls`)

- **[HIGH] Subcontractor Commercial Summary mixes Main Contractor's R 18.5M baseline with Subcontractor's R 0.00 certified figures**  
  - **Observed:** `foreman@maseruelectrical.co.ls` sees `ORIGINAL CONTRACT SUM: R 18 500 000,00` and `REVISED CONTRACT SUM: R 18 500 000,00` alongside `APPROVED VARIATIONS: R 0,00`, `CERTIFIED TO DATE: R 0,00`, and `RETENTION HELD: R 0,00` (because `PA-001` belongs to `agent@thababosiu.co.ls` and subcontractor queries are scoped to their own submissions). This implies the subcontractor's contract is R 18.5M with R 0 certified.  
  - **Reproduction:** Log in as `foreman@maseruelectrical.co.ls` on Maseru Mall Phase 2 and read the 6 Commercial Summary cards.

- **[HIGH] Validation errors render off-screen at the top of `CommercialChainPanel` and expose raw Pydantic `"Value error, "` text**  
  - **Observed:** Submitting `"Submit payment application"` at the bottom of the page with `period_start > period_end` triggers a `422` whose error (`"Value error, Period start must not be after period end"`) renders at the very top of `CommercialChainPanel` above the summary cards, out of the user's viewport.  
  - **Reproduction:** Log in as `foreman@maseruelectrical.co.ls`, scroll to `"Submit payment application"`, enter `period_start = 2026-12-31`, `period_end = 2026-12-01`, and click `"Submit application"`.

- **[HIGH] Subcontractor sees `"New project"` ("You'll be added as main contractor") and Legacy Commercial Records accordion**  
  - **Observed:** Subcontractor sees the legacy commercial accordion with disabled `"Add variation"` (`sub_legacy_submit_disabled: true`) and has no explanation why `"Export register"` on Payment Applications is disabled when empty.  
  - **Reproduction:** Log in as `foreman@maseruelectrical.co.ls`, open Maseru Mall Phase 2, and expand `"Legacy commercial records"`.

---

## 5. Fresh Developer Account (`dev.pilot.*@tridentdev.co.ls`)

- **[BLOCKER] Creating a project as a Developer forces the creator into `main_contractor` and makes it impossible to invite a Main Contractor**  
  - **Observed:** Registering a fresh organization and clicking `"New project"` displays *"You'll be added as this project's main contractor."* and assigns `role: main_contractor` (`fresh_dev_created_project_role: "Your Project Role: Main Contractor"`). Meanwhile, `ProjectInvitationCreate` + `ensure_main_contractor_role` forbid inviting `main_contractor` (`"Main Contractor"` is absent from `#invite-role`). A Developer/Client starting a project on FormWork cannot join as `client` and invite a Main Contractor.  
  - **Reproduction:** Register a new account via `/register`, click `"New project"`, create a project, and try inviting a Main Contractor under `"Project team"`.

- **[HIGH] Newly created projects start with `R 0,00` baseline and zero onboarding guidance**  
  - **Observed:** After a fresh organization creates its first project, all 6 summary cards read `R 0,00` with no prompt to enter the contract sum/retention %, upload a contract document, or issue an instruction first, leaving `"Save proposal"` silently disabled.  
  - **Reproduction:** Register a fresh account, create a project, and open it.

- **[MEDIUM] Revisiting an accepted or rotated invitation link gives generic `"Invitation unavailable"` / flash of `"Loading invitation…"`**  
  - **Observed:** Re-opening an already-accepted invitation URL displays `"Invitation unavailable"` (`410 This invitation has already been accepted`) without distinguishing whether the user is already a project member (with a link straight to `/projects`) vs an expired/replaced link.  
  - **Reproduction:** Accept an invitation as `qs@mokoena.co.ls` and revisit the same `/invitations/accept?token=...` URL.

---

## Deferred (Low Severity & Non-Scope Items)

1. **[LOW] Seeded document URLs point to `https://example.com/...` dead links** — Real file uploads / storage (S3 / Supabase Storage) are explicitly deferred per `docs/HANDOFF.md` §12.4 and require data-model/storage decisions outside Stage 2.
2. **[MEDIUM] `org_admin` organization-level colleague management UI** — Adding a full organization member management module is a new feature outside Stage 2's bugfix scope (and does not block project-level workflows).
