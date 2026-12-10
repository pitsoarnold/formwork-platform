# FormWork current-state stakeholder audit

**Review date:** 10 December 2026  
**Scope:** Repository-level review of the current MVP, its API models/routes,
authorization checks, workflow tests, and frontend user journeys. This is a
product and architecture assessment, not a penetration test or a certification
readiness assessment.

## Executive assessment

The repository supports a credible **workflow prototype** for a shared project
team: a main contractor can create a project, register document links, raise
and respond to RFIs, invite project participants, and move generic commercial
records through a linked instruction-to-payment chain. Membership checks and
project-scoped foreign keys provide a useful starting boundary.

It is **not yet operationally ready for a government or high-value commercial
pilot** without additional controls. The highest-risk differences between the
concept note and the implementation are:

1. The three-layer RBAC and government oversight layer are not implemented.
2. The outbox is an integration queue, not yet a complete, immutable,
   queryable contractual audit register.
3. Commercial workflows are generic linked records, not a configured JBCC/GCC
   valuation and certification engine.
4. The project record lacks programme, milestone, progress, and structured
   document/transmittal data.
5. Operational evidence is limited: the backend test database is SQLite and
   there is no automated browser journey suite in the current repository.

The assessment did not find a reproducible failure in the covered core API
scenarios. It did find material **capability gaps** and places where the
product could be mistaken for a stronger contractual or audit system than it
currently is.

## What works today

| Area | Evidence and value |
|---|---|
| Organisation/project separation | Projects do not carry a tenant ID; project access is granted through tenant-aware memberships. Tests verify an outsider cannot enumerate or open a project. |
| External project collaboration | Main contractors can invite subcontractors, consultants, and clients. An invitee can register and join the shared project. Invitations are expiring and token hashes, rather than raw tokens, are stored. |
| Document history | Documents have integer revisions and preserve revision URLs; archive/restore and archived-document safeguards are implemented. |
| RFI lifecycle | RFIs are linked to project documents and support response, assignment to a project member, and main-contractor close/reopen controls. Cross-project document references are rejected. |
| Commercial chain | Instructions, variations, payment applications, certificates, and payments are project-scoped and linked through a predecessor. The API checks required predecessor status and allowed transitions. |
| Transactional event foundation | Several project, document, invitation, RFI, and commercial actions emit outbox events within the write transaction. |
| Pilot-facing usability | The dashboard presents project membership, documents, RFI controls, and a compact commercial ledger. A project-scoped commercial CSV register was added during this review for QS/finance reconciliation. |

### User-flow checks

Existing async API tests exercise these representative scenarios:

- **Main contractor:** register, create a project, register a document, raise an RFI, and read the resulting project detail.
- **Subcontractor/consultant:** receive a project invitation, register, join, respond to an RFI, and receive assignment.
- **Main contractor governance:** assign an RFI, reject a close before a response exists, close/reopen it after a response, and control team invitations.
- **Boundary/outsider:** a non-member cannot list or open another project; a document from another project cannot be used for an RFI; a non-member cannot be assigned.
- **Commercial roles:** the API prevents cross-project predecessor links and skipping required workflow stages.

These are API-level scenario checks, not a fresh manual browser test across all
stakeholder accounts. Frontend component tests remain small and do not yet
cover the complete multi-account journey.

## Stakeholder findings

| Stakeholder | Current support | Missing or at-risk needs |
|---|---|---|
| Developer / employer / client representative | Can be invited as a project role and see project records. | No employer approval matrix, budget baseline, change authority, progress acceptance, or restricted commercial visibility. |
| Main contractor commercial manager | Can create and progress generic commercial records, manage membership, and close RFIs. | No contract particulars, delegated authority, BOQ/cost-code linkage, valuation schedules, retention, tax/VAT rules, or robust final-account reconciliation. |
| Quantity Surveyor / certifier | Can participate and see the shared commercial chain; records can be exported to CSV. | No BOQ line items, measured quantities, valuation sheets, rate build-ups, payment certificate templates, signed/locked submissions, or formal certifier authority independent of the main contractor. |
| Principal Agent / architect / engineer | Can be invited as a consultant, receive an RFI, and respond. | “Consultant” is a broad role. Site instructions, drawing status, formal transmittals, design responsibility, response deadlines, and approval/signature authority are not first-class workflows. |
| Subcontractor / supplier | Can join, respond to assigned RFIs, and submit permitted commercial stages. | No package scope, purchase order, delivery evidence, notice/claim deadlines, supplier-only access partition, remittance detail, or subcontract payment assessment. |
| Site manager / foreman / HSE officer | Can use the common project workspace. | No daily diary, labour/plant log, inspections, permits, safety incidents, snag/defect workflow, offline field capture, or low-connectivity support. |
| Government / public works / auditor | No oversight portal or ministry API is present. | No purpose-bound data grants, field scopes, time-limited access, consent/authority record, access audit, local-content reporting, aggregation controls, or data-sharing agreement workflow. |
| Finance / lender / funder | Can see generic amounts and payment references within the shared project. | No cash-flow forecast, commitments vs certified vs paid analysis, retention, invoice/accounting integration, facility drawdown evidence, or role-restricted lender view. |
| Tenant administrator / platform operator | Users have an organization role (`org_admin` or `org_member`). | No organization user-management API/UX is evident; no platform-admin identity or operations console exists. The organization role is not the same as platform-admin control. |
| Data protection / legal / independent auditor | The app has JWT auth, project membership checks, and an outbox. | No complete immutable actor-attributed audit trail, retention/legal hold, export/access log, data-subject workflows, incident evidence, or SOC 2 control evidence is present. |

Important overlooked participants for the Southern African contracting context
include the employer's agent/Principal Agent as a distinct authority, the QS as
certifier, contract administrator, subcontractor commercial manager, supplier,
local-content assessor, funder, independent auditor, and ministry data
controller. Do not map all of these to the current generic `consultant` or
`client` roles without a permission and accountability design.

## Gaps, failure modes, and risks

### 1. Authorization is a foundation, not the promised three-layer RBAC

The implemented organization roles are `org_admin` and `org_member`, and
project roles are `main_contractor`, `subcontractor`, `consultant`, and
`client`. Project authorization is primarily membership-based, with specific
operations gated by `main_contractor`. There is no platform-admin role or
central action/resource policy matrix. All project members can read the
project detail payload, including documents, RFIs, and commercial records.

**Risk:** a member may see commercial or document material that the parties
would consider package-confidential, and future ministry access cannot safely
be represented as an ordinary project membership.

**Technical response:** define capability policies (resource + action +
project role + organization context), an explicit platform-operator identity,
and record/document classification before adding more role names. Add
authorization tests for every route and sensitive field.

### 2. Outbox events are not the contractual audit register

The outbox stores event type, aggregate, JSON payload, creation time, and
processing time. The worker prints events and marks them processed. Actor
identifiers appear in some event payloads, but not consistently; there is no
first-class actor, request/correlation ID, before/after state, immutable audit
query API, retention policy, or review UI.

**Risk:** a team may treat the event queue as evidence of who approved what
under a contract when the repository does not yet guarantee that evidence.

**Technical response:** retain the outbox for reliable integrations and create
a separate append-only audit record in the same transaction as each business
mutation. Capture actor, action, resource, project, occurred-at, correlation
ID, reason, and carefully redacted before/after data. Add tamper-evident
retention, authorized search/export, and tests proving all state-changing
routes write audit rows. Do not expose raw outbox contents to ministries.

### 3. Commercial records are not a full JBCC/GCC engine

The current chain validates stage and predecessor status, but the records are
generic title/description/amount/status objects. Contract forms, edition and
particular conditions, notice periods, valuation line items, retention,
deductions, tax, certifier decisions, and statutory payment timelines are not
represented.

**Risk:** generic “approved” or “paid” labels can imply contractual
determinations that have not been modelled or authorized.

**Technical response:** store a versioned contract profile per project; model
instruction/variation/application/certificate as typed records with references
to cost codes and line items; encode transition rules by contract edition and
effective date; preserve each submission/decision as an immutable version;
and require explicit actor authority and reason for each approval/rejection.
Get QS and Principal Agent review before using the workflow for live
certification.

### 4. Core project control and document control are thin

Projects have name, reference, status, and creation time, but no baseline,
programme, milestones, planned/actual dates, or progress evidence. Documents
are external URLs with title, integer revision, and status; drawing number,
discipline, suitability/status codes, originator organization, checksum,
transmittal, and controlled file storage are not first-class fields.

**Risk:** a formal drawing register cannot reliably distinguish a current
construction issue from a superseded or unapproved file link.

**Technical response:** add a minimal project baseline/milestone model, then a
controlled document register with stable document number, revision sequence,
revision reason, status/suitability, issuer, recipients, transmittal, checksum,
and object-storage reference. Keep original files immutable.

### 5. RFI workflow lacks deadline and correspondence controls

RFI title/description, related document, response, assignee, and open/closed
state exist. There are no human-readable RFI numbers, priority, due date,
reminder/escalation, formal instruction generated from an RFI, or complete
correspondence thread.

**Technical response:** introduce stable project-scoped RFI numbers and
append-only messages/attachments, due dates and calendar rules, notification
delivery tracking, and a deliberately explicit conversion from an answered
RFI into an instruction/variation (never an implicit contractual change).

### 6. Identity and organization operations are not pilot-grade yet

The current API has registration, login, and `/me`; an invitation can create a
new tenant for the invitee. The inspected routes do not show password reset,
MFA, session revocation, login throttling, or organization user administration.
Email delivery is also not configured.

**Technical response:** before real project data, implement verified
organization onboarding, password recovery, MFA/SSO plan, session revocation,
rate limiting, email delivery with retries, and support/audit procedures.
Avoid storing credentials or access tokens in logs.

### 7. Infrastructure and verification evidence are incomplete

The tests use an in-memory SQLite fixture. That is fast and useful, but it does
not validate PostgreSQL migrations, JSONB behavior, transaction isolation,
locking, or production performance. No automated full browser flow or SLO
measurement is evident in the checked-in suite.

**Technical response:** add PostgreSQL service CI for migrations and API
integration tests; add deterministic Playwright journeys for contractor,
subcontractor, QS/consultant, and outsider; run concurrency tests for
competing approvals; and instrument request/error/queue latency before
claiming the 200 ms or 99.9% targets.

### 8. CSV export is useful but bounded

The commercial CSV export downloads the records already visible to the
current project member. It includes the available identifiers, stages,
statuses, descriptions, predecessor, amount/currency, due date, payment
reference, and timestamps, with formula-like text neutralized for spreadsheet
software.

It is a convenience for reconciliation, **not** a signed or immutable
contractual report: it has no transition history, actor attribution, approval
signature, generated-at audit record, or server-side export authorization
receipt. The current model also accepts ISO currency codes but has no project
contract-currency policy; Lesotho pilot data needs an explicit LSL/ZAR decision
per contract.

## Recommended build sequence

### Pilot safety gate — do before live public/institutional data

1. **Permission policy:** publish and test a role/action/data matrix, including
   Principal Agent, QS/certifier, employer, subcontractor, and read-only
   auditor. Add resource classification and least-privilege queries.
2. **Audit history:** add complete append-only actor-attributed business audit,
   separate from the outbox. Backfill where possible and clearly mark
   historical actor as unknown.
3. **Contract correctness:** have Southern African QS/legal practitioners
   approve a versioned JBCC/GCC scope and decision matrix before automating
   payment certification.
4. **Operations:** PostgreSQL migration/integration CI, backups/restore drill,
   secrets handling, rate limits, email retries, error monitoring, and incident
   response.
5. **Pilot agreement:** data-controller/processor roles, purpose, retention,
   breach response, support SLA, data export/exit, and human override process.

### Product sequence after the safety gate

1. Formal project setup: employer, contract profile, parties, baseline,
   milestones, and contract currency.
2. Controlled documents/transmittals and a full RFI correspondence register.
3. Typed instructions, variations, BOQ-linked valuations, certificates,
   retention, and payment reconciliation.
4. Field diary, progress evidence, HSE/quality/snags, and offline capture.
5. Procurement packages, purchase orders, delivery evidence, and supplier
   collaboration.
6. Cash-flow and accounting integrations (Xero/Sage) without moving funds.
7. Oversight as a separate purpose-bound data product: approval workflow,
   minimal datasets, field-level scope, time expiry, access log, aggregation and
   small-cell suppression, and independent governance review.

Keep the current shared-schema modular monolith until tenancy requirements and
data classification are clear. Schema-per-tenant or dedicated databases are
not an automatic security upgrade for cross-organization projects; define
membership and project-sharing semantics first, then implement isolation and
operational migration strategy with measured requirements.

## Work completed in this review

Added a project-scoped **Export CSV** action to the commercial workflow.
The export is UTF-8/Excel-friendly, quotes fields, preserves linked record
identifiers, neutralizes spreadsheet formulas in text, and does not add a new
backend permission surface. Focused frontend tests cover quoting and formula
neutralization. This is intentionally a small QS/finance reconciliation aid,
not a substitute for the audit and certificate controls above.
