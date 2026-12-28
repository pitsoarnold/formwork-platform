import { useState, type FormEvent, type ReactNode } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'

import { apiClient, getApiErrorMessage } from '../api/client'
import type {
  CommercialSummary,
  Document,
  Instruction,
  Notification,
  PaymentApplication,
  PaymentCertificate,
  ProjectRole,
  RFI,
  Variation,
} from '../api/types'

interface CommercialChainPanelProps {
  projectId: string
  projectReference: string
  currency: string
  retentionPercentage: string
  role: ProjectRole | null
  currentUserId: string | undefined
  rfis: RFI[]
  documents: Document[]
}

type RequestMethod = 'post' | 'patch'
type ErrorSection = 'top' | 'instructions' | 'variations' | 'payments'

function scrollToActionSection(actionUrl: string) {
  const queryIndex = actionUrl.indexOf('?')
  if (queryIndex === -1) return
  const params = new URLSearchParams(actionUrl.slice(queryIndex + 1))
  const tab = params.get('tab')
  if (!tab) return
  const target = document.getElementById(`section-${tab}`)
  target?.scrollIntoView({ behavior: 'smooth', block: 'start' })
}

function formatAmount(value: string | number, currency: string) {
  return new Intl.NumberFormat('en-ZA', {
    style: 'currency',
    currency,
    minimumFractionDigits: 2,
  }).format(Number(value))
}

function csvCell(value: unknown) {
  const text = value == null ? '' : String(value)
  const safe = /^\s*[=+\-@]/.test(text) ? `'${text}` : text
  return `"${safe.replaceAll('"', '""')}"`
}

function downloadCsv(
  projectReference: string,
  registerName: string,
  headers: string[],
  rows: unknown[][],
) {
  const safeReference =
    projectReference.toLowerCase().replace(/[^a-z0-9]+/g, '-') || 'project'
  const content = `\uFEFF${[
    headers,
    ...rows,
  ]
    .map((row) => row.map(csvCell).join(','))
    .join('\r\n')}\r\n`
  const url = URL.createObjectURL(
    new Blob([content], { type: 'text/csv;charset=utf-8' }),
  )
  const link = document.createElement('a')
  link.href = url
  link.download = `${safeReference}-${registerName}.csv`
  link.click()
  window.setTimeout(() => URL.revokeObjectURL(url), 0)
}

function statusStyle(status: string) {
  if (['approved', 'certified', 'acknowledged', 'paid_tracked'].includes(status)) {
    return 'bg-green-900 text-white'
  }
  if (['rejected', 'disputed'].includes(status)) {
    return 'bg-red-900 text-white'
  }
  if (['issued', 'submitted'].includes(status)) {
    return 'bg-amber-800 text-white'
  }
  if (['under_review', 'assessed'].includes(status)) {
    return 'bg-navy text-white'
  }
  return 'bg-slate-700 text-white'
}

function RegisterTable({
  label,
  headers,
  children,
}: {
  label: string
  headers: string[]
  children: ReactNode
}) {
  return (
    <div
      className="max-w-full overflow-x-auto border border-slate-300"
      tabIndex={0}
      role="region"
      aria-label={label}
    >
      <table className="w-full min-w-[720px] border-collapse text-left text-sm">
        <caption className="sr-only">{label}</caption>
        <thead className="bg-slate-100 text-xs uppercase tracking-wider text-slate-600">
          <tr>
            {headers.map((header) => (
              <th key={header} scope="col" className="px-3 py-2.5 font-semibold">
                {header}
              </th>
            ))}
          </tr>
        </thead>
        <tbody className="divide-y divide-slate-200">{children}</tbody>
      </table>
    </div>
  )
}

export function CommercialChainPanel({
  projectId,
  projectReference,
  currency,
  retentionPercentage,
  role,
  currentUserId,
  rfis,
  documents,
}: CommercialChainPanelProps) {
  const queryClient = useQueryClient()
  const [referenceNumber, setReferenceNumber] = useState('')
  const [instructionTitle, setInstructionTitle] = useState('')
  const [instructionDetails, setInstructionDetails] = useState('')
  const [instructionRfiId, setInstructionRfiId] = useState('')
  const [instructionDocumentId, setInstructionDocumentId] = useState('')
  const [variationNumber, setVariationNumber] = useState('')
  const [variationTitle, setVariationTitle] = useState('')
  const [variationDescription, setVariationDescription] = useState('')
  const [variationAmount, setVariationAmount] = useState('')
  const [variationSource, setVariationSource] = useState('')
  const [applicationNumber, setApplicationNumber] = useState('')
  const [periodStart, setPeriodStart] = useState('')
  const [periodEnd, setPeriodEnd] = useState('')
  const [applicationAmount, setApplicationAmount] = useState('')
  const [assessmentAmounts, setAssessmentAmounts] = useState<
    Record<string, string>
  >({})
  const [certificationAmounts, setCertificationAmounts] = useState<
    Record<string, string>
  >({})
  const [retentionAmounts, setRetentionAmounts] = useState<
    Record<string, string>
  >({})
  const [certificateNumbers, setCertificateNumbers] = useState<
    Record<string, string>
  >({})
  const [rejectingVariationId, setRejectingVariationId] = useState<
    string | null
  >(null)
  const [rejectionReasons, setRejectionReasons] = useState<
    Record<string, string>
  >({})
  const [paymentReferences, setPaymentReferences] = useState<
    Record<string, string>
  >({})
  const [sectionErrors, setSectionErrors] = useState<
    Partial<Record<ErrorSection, string>>
  >({})

  const instructionsQuery = useQuery({
    queryKey: ['commercial-chain', projectId, 'instructions'],
    queryFn: async () => {
      const { data } = await apiClient.get<Instruction[]>(
        `/api/projects/${projectId}/instructions`,
      )
      return data
    },
  })
  const variationsQuery = useQuery({
    queryKey: ['commercial-chain', projectId, 'variations'],
    queryFn: async () => {
      const { data } = await apiClient.get<Variation[]>(
        `/api/projects/${projectId}/variations`,
      )
      return data
    },
  })
  const applicationsQuery = useQuery({
    queryKey: ['commercial-chain', projectId, 'applications'],
    queryFn: async () => {
      const { data } = await apiClient.get<PaymentApplication[]>(
        `/api/projects/${projectId}/payment-applications`,
      )
      return data
    },
  })
  const certificatesQuery = useQuery({
    queryKey: ['commercial-chain', projectId, 'certificates'],
    queryFn: async () => {
      const { data } = await apiClient.get<PaymentCertificate[]>(
        `/api/projects/${projectId}/payment-certificates`,
      )
      return data
    },
  })
  const summaryQuery = useQuery({
    queryKey: ['commercial-chain', projectId, 'summary'],
    queryFn: async () => {
      const { data } = await apiClient.get<CommercialSummary>(
        `/api/projects/${projectId}/commercial-summary`,
      )
      return data
    },
  })
  const notificationsQuery = useQuery({
    queryKey: ['notifications', projectId],
    queryFn: async () => {
      const { data } = await apiClient.get<Notification[]>(
        '/api/notifications?unread_only=true&limit=100',
      )
      return data.filter((notification) => notification.project_id === projectId)
    },
  })

  const actionMutation = useMutation({
    mutationFn: async (request: {
      method: RequestMethod
      path: string
      payload?: object
      section?: ErrorSection
    }) => {
      await apiClient.request({
        method: request.method,
        url: request.path,
        data: request.payload,
      })
    },
    onSuccess: async (_result, request) => {
      setSectionErrors({})
      if (request.method === 'post' && request.path.endsWith('/instructions')) {
        setReferenceNumber('')
        setInstructionTitle('')
        setInstructionDetails('')
        setInstructionRfiId('')
        setInstructionDocumentId('')
      } else if (
        request.method === 'post' &&
        request.path.endsWith('/variations')
      ) {
        setVariationNumber('')
        setVariationTitle('')
        setVariationDescription('')
        setVariationAmount('')
        setVariationSource('')
      } else if (
        request.method === 'post' &&
        request.path.endsWith('/payment-applications')
      ) {
        setApplicationNumber('')
        setPeriodStart('')
        setPeriodEnd('')
        setApplicationAmount('')
      }
      await Promise.all([
        queryClient.invalidateQueries({
          queryKey: ['commercial-chain', projectId],
        }),
        queryClient.invalidateQueries({
          queryKey: ['notifications', projectId],
        }),
        queryClient.invalidateQueries({ queryKey: ['project', projectId] }),
      ])
    },
    onError: (error: unknown, request) => {
      const targetSection = request.section ?? 'top'
      setSectionErrors({ [targetSection]: getApiErrorMessage(error) })
    },
  })

  const canIssue = [
    'main_contractor',
    'consultant',
    'principal_agent',
  ].includes(role ?? '')
  const canReview = ['main_contractor', 'consultant', 'principal_agent'].includes(
    role ?? '',
  )
  const isQs = role === 'quantity_surveyor'
  const isMainContractor = role === 'main_contractor'
  const canPropose = ['main_contractor', 'subcontractor'].includes(role ?? '')
  const summary = summaryQuery.data
  const instructions = instructionsQuery.data ?? []
  const variations = variationsQuery.data ?? []
  const applications = applicationsQuery.data ?? []
  const certificates = certificatesQuery.data ?? []

  function submitInstruction(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    actionMutation.mutate({
      method: 'post',
      path: `/api/projects/${projectId}/instructions`,
      section: 'instructions',
      payload: {
        reference_number: referenceNumber,
        title: instructionTitle,
        details: instructionDetails,
        ...(instructionRfiId ? { linked_rfi_id: instructionRfiId } : {}),
        ...(instructionDocumentId
          ? { supporting_document_id: instructionDocumentId }
          : {}),
      },
    })
  }

  function submitVariation(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    actionMutation.mutate({
      method: 'post',
      path: `/api/projects/${projectId}/variations`,
      section: 'variations',
      payload: {
        variation_number: variationNumber,
        title: variationTitle,
        description: variationDescription,
        claimed_amount: variationAmount,
        ...(variationSource.startsWith('rfi:')
          ? { source_rfi_id: variationSource.slice(4) }
          : { source_instruction_id: variationSource.slice(12) }),
      },
    })
  }

  function submitApplication(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    actionMutation.mutate({
      method: 'post',
      path: `/api/projects/${projectId}/payment-applications`,
      section: 'payments',
      payload: {
        application_number: applicationNumber,
        period_start: periodStart,
        period_end: periodEnd,
        claimed_amount: applicationAmount,
      },
    })
  }

  function transitionVariation(
    variation: Variation,
    status: Variation['status'],
    extra: object = {},
  ) {
    actionMutation.mutate({
      method: 'patch',
      path: `/api/projects/${projectId}/variations/${variation.id}`,
      section: 'variations',
      payload: { status, ...extra },
    })
  }

  function markNotificationRead(notification: Notification) {
    actionMutation.mutate({
      method: 'patch',
      path: `/api/notifications/${notification.id}`,
      section: 'top',
      payload: { is_read: true },
    })
  }

  async function markAllNotificationsRead() {
    const unread = notificationsQuery.data ?? []
    await Promise.all(
      unread.map((item) =>
        apiClient.patch(`/api/notifications/${item.id}`, { is_read: true }),
      ),
    )
    await queryClient.invalidateQueries({ queryKey: ['notifications', projectId] })
  }

  return (
    <section className="min-w-0 space-y-6 print:space-y-4">
      <header className="flex flex-col justify-between gap-3 border-b-2 border-navy pb-4 sm:flex-row sm:items-end">
        <div>
          <p className="eyebrow">
            Contract administration / {projectReference} · Retention {retentionPercentage}% · {currency}
          </p>
          <h2 className="card-title mt-1">Commercial chain</h2>
          <p className="mt-1 text-sm text-muted">
            Governed instructions, variation assessment, and payment certification.
          </p>
        </div>
        <div className="flex flex-wrap gap-2 print:hidden">
          <button
            type="button"
            className="button-secondary min-h-9 px-3"
            onClick={() =>
              downloadCsv(
                projectReference,
                'commercial-summary',
                ['Measure', 'Amount', 'Currency'],
                [
                  ['Original contract sum', summary?.original_contract_sum, currency],
                  ['Approved variations', summary?.approved_variations, currency],
                  ['Pending variations', summary?.pending_variations, currency],
                  ['Revised contract sum', summary?.revised_contract_sum, currency],
                  ['Certified to date', summary?.certified_to_date, currency],
                  ['Retention held', summary?.retention_held, currency],
                ],
              )
            }
          >
            Export summary CSV
          </button>
          <button
            type="button"
            className="button-secondary min-h-9 px-3"
            onClick={() => window.print()}
          >
            Print registers
          </button>
        </div>
      </header>

      {sectionErrors.top && (
        <p className="form-error" role="alert">
          <span aria-hidden="true">!</span>
          {sectionErrors.top}
        </p>
      )}

      {notificationsQuery.data && notificationsQuery.data.length > 0 && (
        <aside className="border border-amber-700 bg-amber-50 p-4 print:hidden">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h3 className="text-sm font-bold text-amber-950">Action required</h3>
            {notificationsQuery.data.length > 1 && (
              <button
                type="button"
                className="text-xs font-bold uppercase tracking-wide text-amber-950 underline hover:text-navy"
                onClick={() => void markAllNotificationsRead()}
              >
                Mark all read
              </button>
            )}
          </div>
          <ul className="mt-2 divide-y divide-amber-200">
            {notificationsQuery.data.map((notification) => (
              <li
                key={notification.id}
                className="flex flex-wrap items-center justify-between gap-3 py-2 text-sm"
              >
                <button
                  type="button"
                  className="text-left hover:underline"
                  onClick={() => scrollToActionSection(notification.action_url)}
                >
                  <strong className="text-amber-950">{notification.title}</strong>
                  <span className="ml-2 text-amber-900">
                    {notification.message}
                  </span>
                </button>
                <button
                  type="button"
                  className="button-secondary min-h-8 shrink-0 px-2"
                  onClick={() => markNotificationRead(notification)}
                  aria-label={`Mark ${notification.title} as read`}
                >
                  Mark read
                </button>
              </li>
            ))}
          </ul>
        </aside>
      )}

      {summary && (
        <div className="space-y-2">
          <dl className="grid gap-3 sm:grid-cols-2 xl:grid-cols-3">
            {[
              [
                role === 'subcontractor'
                  ? 'Main contract baseline'
                  : 'Original contract sum',
                summary.original_contract_sum,
              ],
              [
                role === 'subcontractor'
                  ? 'Your approved variations'
                  : 'Approved variations',
                summary.approved_variations,
              ],
              [
                role === 'subcontractor'
                  ? 'Your pending variations'
                  : 'Pending variations',
                summary.pending_variations,
              ],
              [
                role === 'subcontractor'
                  ? 'Contract + your variations'
                  : 'Revised contract sum',
                summary.revised_contract_sum,
              ],
              [
                role === 'subcontractor'
                  ? 'Your certified to date'
                  : 'Certified to date',
                summary.certified_to_date,
              ],
              [
                role === 'subcontractor'
                  ? 'Your retention held'
                  : 'Retention held',
                summary.retention_held,
              ],
            ].map(([label, amount]) => (
              <div key={label} className="border border-slate-300 bg-white p-4">
                <dt className="text-xs font-semibold uppercase tracking-wide text-slate-600">
                  {label}
                </dt>
                <dd className="mt-2 font-serif text-lg font-semibold text-ink">
                  {formatAmount(String(amount), currency)}
                </dd>
              </div>
            ))}
          </dl>
          {role === 'subcontractor' && (
            <p className="text-xs text-muted">
              Variation, certified, and retention figures reflect your own
              submissions alongside the project’s main contract baseline.
            </p>
          )}
        </div>
      )}

      <section id="section-instructions" className="space-y-3">
        <div className="flex flex-wrap items-end justify-between gap-2">
          <div>
            <h3 className="font-serif text-base font-semibold text-ink">
              Instructions register
            </h3>
            <p className="text-xs text-muted">
              {summary?.pending_instructions_count ?? 0} instructions awaiting acknowledgement
            </p>
          </div>
          <button
            type="button"
            className="button-secondary min-h-8 px-2 print:hidden"
            onClick={() =>
              downloadCsv(
                projectReference,
                'instructions-register',
                ['Reference', 'Title', 'Details', 'Issued by', 'Issued at', 'Status'],
                instructions.map((item) => [
                  item.reference_number,
                  item.title,
                  item.details,
                  item.issued_by_user_id,
                  item.issued_at,
                  item.status,
                ]),
              )
            }
            disabled={instructions.length === 0}
          >
            Export register
          </button>
        </div>
        <RegisterTable
          label="Instructions register"
          headers={['Reference', 'Instruction', 'Issued by / date', 'Status', 'Action']}
        >
          {instructions.length ? (
            instructions.map((instruction) => (
              <tr key={instruction.id} className="align-top">
                <th scope="row" className="px-3 py-3 font-semibold text-ink">
                  {instruction.reference_number}
                </th>
                <td className="px-3 py-3">
                  <p className="font-medium text-ink">{instruction.title}</p>
                  <p className="mt-1 max-w-xl whitespace-normal text-xs text-muted">
                    {instruction.details}
                  </p>
                </td>
                <td className="px-3 py-3 text-xs text-slate-600">
                  {instruction.issued_by_role.replaceAll('_', ' ')}
                  <br />
                  {new Date(instruction.issued_at).toLocaleDateString()}
                </td>
                <td className="px-3 py-3">
                  <span className={`inline-block px-2 py-1 text-xs font-bold uppercase ${statusStyle(instruction.status)}`}>
                    {instruction.status}
                  </span>
                </td>
                <td className="px-3 py-3 print:hidden">
                  {instruction.status === 'issued' &&
                    ['main_contractor', 'subcontractor'].includes(role ?? '') &&
                    instruction.issued_by_user_id !== currentUserId && (
                      <button
                        type="button"
                        className="button-secondary min-h-8 px-2"
                        onClick={() =>
                          actionMutation.mutate({
                            method: 'patch',
                            path: `/api/projects/${projectId}/instructions/${instruction.id}`,
                            payload: { status: 'acknowledged' },
                          })
                        }
                      >
                        Acknowledge
                      </button>
                    )}
                  {instruction.status === 'acknowledged' && canIssue && (
                    <button
                      type="button"
                      className="button-secondary min-h-8 px-2"
                      onClick={() =>
                        actionMutation.mutate({
                          method: 'patch',
                          path: `/api/projects/${projectId}/instructions/${instruction.id}`,
                          payload: { status: 'closed' },
                        })
                      }
                    >
                      Close
                    </button>
                  )}
                </td>
              </tr>
            ))
          ) : (
            <tr>
              <td colSpan={5} className="px-3 py-4 text-sm text-muted">
                No instructions have been issued.
              </td>
            </tr>
          )}
        </RegisterTable>

        {canIssue && (
          <form
            onSubmit={submitInstruction}
            className="grid gap-3 border border-slate-300 bg-white p-4 sm:grid-cols-2 print:hidden"
            aria-label="Issue a site instruction"
          >
            <h4 className="sm:col-span-2 text-sm font-bold text-ink">
              Issue site instruction
            </h4>
            <label className="field">
              <span>Reference</span>
              <input
                value={referenceNumber}
                onChange={(event) => setReferenceNumber(event.target.value)}
                maxLength={50}
                required
              />
            </label>
            <label className="field">
              <span>Title</span>
              <input
                value={instructionTitle}
                onChange={(event) => setInstructionTitle(event.target.value)}
                maxLength={200}
                required
              />
            </label>
            <label className="field sm:col-span-2">
              <span>Details</span>
              <textarea
                value={instructionDetails}
                onChange={(event) => setInstructionDetails(event.target.value)}
                maxLength={10_000}
                rows={2}
                required
              />
            </label>
            <label className="field">
              <span>Related RFI (optional)</span>
              <select
                value={instructionRfiId}
                onChange={(event) => setInstructionRfiId(event.target.value)}
              >
                <option value="">None</option>
                {rfis.map((rfi) => (
                  <option key={rfi.id} value={rfi.id}>
                    {rfi.title}
                  </option>
                ))}
              </select>
            </label>
            <label className="field">
              <span>Supporting document (optional)</span>
              <select
                value={instructionDocumentId}
                onChange={(event) =>
                  setInstructionDocumentId(event.target.value)
                }
              >
                <option value="">None</option>
                {documents
                  .filter((document) => document.status === 'current')
                  .map((document) => (
                    <option key={document.id} value={document.id}>
                      {document.title} - Rev {document.revision}.0
                    </option>
                  ))}
              </select>
            </label>
            <div className="sm:col-span-2">
              {sectionErrors.instructions && (
                <p className="form-error mb-3" role="alert">
                  <span aria-hidden="true">!</span>
                  {sectionErrors.instructions}
                </p>
              )}
              <button className="button-primary" disabled={actionMutation.isPending}>
                Issue instruction
              </button>
            </div>
          </form>
        )}
      </section>

      <section id="section-variations" className="space-y-3">
        <div className="flex flex-wrap items-end justify-between gap-2">
          <div>
            <h3 className="font-serif text-base font-semibold text-ink">
              Variation register
            </h3>
            <p className="text-xs text-muted">
              {summary?.outstanding_variations.length ?? 0} variations awaiting assessment or decision
            </p>
          </div>
          <button
            type="button"
            className="button-secondary min-h-8 px-2 print:hidden"
            onClick={() =>
              downloadCsv(
                projectReference,
                'variation-register',
                ['Variation', 'Title', 'Status', 'Claimed', 'Assessed', 'Certified', 'Source RFI'],
                variations.map((item) => [
                  item.variation_number,
                  item.title,
                  item.status,
                  item.claimed_amount,
                  item.assessed_amount,
                  item.certified_amount,
                  rfis.find((rfi) => rfi.id === item.source_rfi_id)?.title ??
                    instructions.find(
                      (instruction) =>
                        instruction.id === item.source_instruction_id,
                    )?.reference_number,
                ]),
              )
            }
            disabled={variations.length === 0}
          >
            Export register
          </button>
        </div>
        <RegisterTable
          label="Variation register"
          headers={['Variation', 'Source / description', 'Claimed', 'Assessed', 'Certified', 'Status', 'Action']}
        >
          {variations.length ? (
            variations.map((variation) => (
              <tr key={variation.id} className="align-top">
                <th scope="row" className="px-3 py-3 font-semibold text-ink">
                  {variation.variation_number}
                  <p className="mt-1 font-normal">{variation.title}</p>
                </th>
                <td className="max-w-sm whitespace-normal px-3 py-3 text-xs text-slate-600">
                  {rfis.find((rfi) => rfi.id === variation.source_rfi_id)?.title ??
                    instructions.find(
                      (instruction) =>
                        instruction.id === variation.source_instruction_id,
                    )?.reference_number ??
                    'Linked instruction'}
                  <p className="mt-1">{variation.description}</p>
                </td>
                <td className="whitespace-nowrap px-3 py-3">{formatAmount(variation.claimed_amount, currency)}</td>
                <td className="whitespace-nowrap px-3 py-3">
                  {variation.assessed_amount == null ? '—' : formatAmount(variation.assessed_amount, currency)}
                </td>
                <td className="whitespace-nowrap px-3 py-3">
                  {variation.certified_amount == null ? '—' : formatAmount(variation.certified_amount, currency)}
                </td>
                <td className="px-3 py-3">
                  <span className={`inline-block px-2 py-1 text-xs font-bold uppercase ${statusStyle(variation.status)}`}>
                    {variation.status.replaceAll('_', ' ')}
                  </span>
                  {variation.status === 'rejected' && variation.rejection_reason && (
                    <p className="mt-1 max-w-44 whitespace-normal text-xs text-red-800">
                      {variation.rejection_reason}
                    </p>
                  )}
                </td>
                <td className="min-w-48 px-3 py-3 print:hidden">
                  <div className="flex flex-col gap-2">
                    {variation.status === 'proposed' && canPropose && (
                      <button
                        type="button"
                        className="button-secondary min-h-8 px-2"
                        onClick={() => transitionVariation(variation, 'submitted')}
                      >
                        Submit
                      </button>
                    )}
                    {variation.status === 'submitted' && isQs && (
                      <button
                        type="button"
                        className="button-secondary min-h-8 px-2"
                        onClick={() => transitionVariation(variation, 'under_review')}
                      >
                        Begin assessment
                      </button>
                    )}
                    {(variation.status === 'submitted' ||
                      variation.status === 'under_review') &&
                      !isQs && (
                        <span className="text-xs text-muted">
                          Awaiting QS assessment
                        </span>
                      )}
                    {variation.status === 'under_review' && isQs && (
                      <form
                        className="flex flex-wrap items-end gap-1.5"
                        onSubmit={(event) => {
                          event.preventDefault()
                          transitionVariation(variation, 'assessed', {
                            assessed_amount: assessmentAmounts[variation.id],
                          })
                        }}
                      >
                        <label
                          className="flex flex-col text-[11px] font-medium text-slate-600"
                          htmlFor={`assess-${variation.id}`}
                        >
                          Assessed ({currency})
                          <input
                            id={`assess-${variation.id}`}
                            type="number"
                            min="0"
                            step="0.01"
                            placeholder="0.00"
                            className="mt-0.5 min-h-8 w-32 rounded-sm border border-slate-300 px-2 text-sm text-ink"
                            value={assessmentAmounts[variation.id] ?? ''}
                            onChange={(event) =>
                              setAssessmentAmounts((values) => ({
                                ...values,
                                [variation.id]: event.target.value,
                              }))
                            }
                            required
                          />
                        </label>
                        <button className="button-primary min-h-8 px-2">
                          Assess
                        </button>
                      </form>
                    )}
                    {variation.status === 'assessed' && canReview && (
                      rejectingVariationId === variation.id ? (
                        <form
                          className="flex flex-col gap-1.5"
                          onSubmit={(event) => {
                            event.preventDefault()
                            const reason = (
                              rejectionReasons[variation.id] ?? ''
                            ).trim()
                            if (!reason) return
                            transitionVariation(variation, 'rejected', {
                              rejection_reason: reason,
                            })
                            setRejectingVariationId(null)
                          }}
                        >
                          <label
                            className="sr-only"
                            htmlFor={`reject-reason-${variation.id}`}
                          >
                            Rejection reason for {variation.variation_number}
                          </label>
                          <input
                            id={`reject-reason-${variation.id}`}
                            className="min-h-8 w-full rounded-sm border border-slate-300 px-2 text-xs"
                            placeholder="Reason for rejection"
                            value={rejectionReasons[variation.id] ?? ''}
                            onChange={(event) =>
                              setRejectionReasons((values) => ({
                                ...values,
                                [variation.id]: event.target.value,
                              }))
                            }
                            required
                          />
                          <div className="flex gap-1">
                            <button
                              type="submit"
                              className="button-primary min-h-8 px-2"
                              disabled={!(rejectionReasons[variation.id] ?? '').trim()}
                            >
                              Confirm reject
                            </button>
                            <button
                              type="button"
                              className="button-secondary min-h-8 px-2"
                              onClick={() => setRejectingVariationId(null)}
                            >
                              Cancel
                            </button>
                          </div>
                        </form>
                      ) : (
                        <div className="flex flex-wrap gap-1">
                          <button
                            type="button"
                            className="button-primary min-h-8 px-2"
                            onClick={() => transitionVariation(variation, 'approved')}
                          >
                            Approve
                          </button>
                          <button
                            type="button"
                            className="button-secondary min-h-8 px-2"
                            onClick={() => setRejectingVariationId(variation.id)}
                          >
                            Reject
                          </button>
                        </div>
                      )
                    )}
                    {variation.status === 'approved' &&
                      (isQs || isMainContractor) && (
                        <form
                          className="flex flex-wrap gap-1"
                          onSubmit={(event) => {
                            event.preventDefault()
                            transitionVariation(variation, 'certified', {
                              certified_amount:
                                certificationAmounts[variation.id],
                            })
                          }}
                        >
                          <label
                            className="sr-only"
                            htmlFor={`certify-${variation.id}`}
                          >
                            Certified amount for {variation.variation_number}
                          </label>
                          <input
                            id={`certify-${variation.id}`}
                            type="number"
                            min="0"
                            step="0.01"
                            className="min-h-8 w-28 rounded-sm border border-slate-300 px-2"
                            value={certificationAmounts[variation.id] ?? ''}
                            onChange={(event) =>
                              setCertificationAmounts((values) => ({
                                ...values,
                                [variation.id]: event.target.value,
                              }))
                            }
                            required
                          />
                          <button className="button-primary min-h-8 px-2">
                            Certify
                          </button>
                        </form>
                      )}
                  </div>
                </td>
              </tr>
            ))
          ) : (
            <tr>
              <td colSpan={7} className="px-3 py-4 text-sm text-muted">
                No variations have been submitted.
              </td>
            </tr>
          )}
        </RegisterTable>

        {canPropose && (
          <form
            onSubmit={submitVariation}
            className="grid gap-3 border border-slate-300 bg-white p-4 sm:grid-cols-2 print:hidden"
            aria-label="Propose a variation"
          >
            <h4 className="sm:col-span-2 text-sm font-bold text-ink">
              Propose variation
            </h4>
            <label className="field">
              <span>Variation number</span>
              <input
                value={variationNumber}
                onChange={(event) => setVariationNumber(event.target.value)}
                maxLength={50}
                required
              />
            </label>
            <label className="field">
              <span>Title</span>
              <input
                value={variationTitle}
                onChange={(event) => setVariationTitle(event.target.value)}
                maxLength={200}
                required
              />
            </label>
            <label className="field">
              <span>Claimed amount ({currency})</span>
              <input
                type="number"
                min="0"
                step="0.01"
                value={variationAmount}
                onChange={(event) => setVariationAmount(event.target.value)}
                required
              />
            </label>
            <label className="field">
              <span>Related instruction or RFI</span>
              <select
                value={variationSource}
                onChange={(event) => setVariationSource(event.target.value)}
                required
              >
                <option value="">Select a source record</option>
                <optgroup label="Instructions">
                  {instructions.map((instruction) => (
                    <option
                      key={instruction.id}
                      value={`instruction:${instruction.id}`}
                    >
                      {instruction.reference_number} - {instruction.title}
                    </option>
                  ))}
                </optgroup>
                <optgroup label="Requests for information">
                  {rfis.map((rfi) => (
                    <option key={rfi.id} value={`rfi:${rfi.id}`}>
                      {rfi.title}
                    </option>
                  ))}
                </optgroup>
              </select>
            </label>
            <label className="field sm:col-span-2">
              <span>Description</span>
              <textarea
                value={variationDescription}
                onChange={(event) => setVariationDescription(event.target.value)}
                maxLength={10_000}
                rows={2}
                required
              />
            </label>
            <div className="space-y-2 sm:col-span-2">
              {sectionErrors.variations && (
                <p className="form-error" role="alert">
                  <span aria-hidden="true">!</span>
                  {sectionErrors.variations}
                </p>
              )}
              {instructions.length === 0 && rfis.length === 0 ? (
                <p className="field-hint">
                  Issue a site instruction or raise an RFI first before proposing a variation.
                </p>
              ) : !variationSource ? (
                <p className="field-hint">
                  Select a related instruction or RFI above to enable saving.
                </p>
              ) : null}
              <button
                className="button-primary"
                disabled={!variationSource || actionMutation.isPending}
              >
                Save proposal
              </button>
            </div>
          </form>
        )}
      </section>

      <section id="section-payments" className="space-y-3">
        <div className="flex flex-wrap items-end justify-between gap-2">
          <div>
            <h3 className="font-serif text-base font-semibold text-ink">
              Payment applications and certificates
            </h3>
            <p className="text-xs text-muted">
              Applications are submitted by contractors; certificates are issued separately by the QS.
            </p>
          </div>
          <button
            type="button"
            className="button-secondary min-h-8 px-2 print:hidden"
            onClick={() =>
              downloadCsv(
                projectReference,
                'payment-register',
                ['Application', 'Period start', 'Period end', 'Claimed', 'Status', 'Certificate', 'Certified', 'Retention'],
                applications.map((application) => {
                  const certificate = certificates.find(
                    (item) => item.payment_application_id === application.id,
                  )
                  return [
                    application.application_number,
                    application.period_start,
                    application.period_end,
                    application.claimed_amount,
                    application.status,
                    certificate?.certificate_number,
                    certificate?.certified_amount,
                    certificate?.retention_amount,
                  ]
                }),
              )
            }
            disabled={applications.length === 0}
          >
            Export register
          </button>
        </div>
        <RegisterTable
          label="Payment application and certificate register"
          headers={['Application / period', 'Claimed', 'Certified', 'Retention', 'Certificate', 'Status', 'Action']}
        >
          {applications.length ? (
            applications.map((application) => {
              const certificate = certificates.find(
                (item) => item.payment_application_id === application.id,
              )
              return (
                <tr key={application.id} className="align-top">
                  <th scope="row" className="px-3 py-3 font-semibold text-ink">
                    {application.application_number}
                    <p className="mt-1 text-xs font-normal text-muted">
                      {application.period_start} to {application.period_end}
                    </p>
                  </th>
                  <td className="whitespace-nowrap px-3 py-3">
                    {formatAmount(application.claimed_amount, currency)}
                  </td>
                  <td className="whitespace-nowrap px-3 py-3">
                    {certificate
                      ? formatAmount(certificate.certified_amount, currency)
                      : '—'}
                  </td>
                  <td className="whitespace-nowrap px-3 py-3">
                    {certificate
                      ? formatAmount(certificate.retention_amount, currency)
                      : '—'}
                  </td>
                  <td className="px-3 py-3">
                    {certificate?.certificate_number ?? 'Pending'}
                  </td>
                  <td className="px-3 py-3">
                    <span className={`inline-block px-2 py-1 text-xs font-bold uppercase ${statusStyle(application.status)}`}>
                      {application.status.replaceAll('_', ' ')}
                    </span>
                  </td>
                  <td className="min-w-48 px-3 py-3 print:hidden">
                    {application.status === 'submitted' && isQs && (
                      <button
                        type="button"
                        className="button-secondary min-h-8 px-2"
                        onClick={() =>
                          actionMutation.mutate({
                            method: 'patch',
                            path: `/api/projects/${projectId}/payment-applications/${application.id}`,
                            payload: { status: 'under_review' },
                          })
                        }
                      >
                        Begin review
                      </button>
                    )}
                    {application.status === 'under_review' && isQs && (
                      <div className="space-y-2">
                        <form
                          className="flex flex-wrap items-end gap-1.5"
                          onSubmit={(event) => {
                            event.preventDefault()
                            const customRetention =
                              retentionAmounts[application.id]?.trim()
                            actionMutation.mutate({
                              method: 'post',
                              path: `/api/projects/${projectId}/payment-certificates`,
                              section: 'payments',
                              payload: {
                                payment_application_id: application.id,
                                certificate_number:
                                  certificateNumbers[application.id],
                                certified_amount:
                                  certificationAmounts[application.id] ??
                                  application.claimed_amount,
                                ...(customRetention
                                  ? { retention_amount: customRetention }
                                  : {}),
                              },
                            })
                          }}
                        >
                          <label
                            className="flex flex-col text-[11px] font-medium text-slate-600"
                            htmlFor={`cert-number-${application.id}`}
                          >
                            Cert no.
                            <input
                              id={`cert-number-${application.id}`}
                              className="mt-0.5 min-h-8 w-24 rounded-sm border border-slate-300 px-2 text-sm text-ink"
                              value={certificateNumbers[application.id] ?? ''}
                              onChange={(event) =>
                                setCertificateNumbers((values) => ({
                                  ...values,
                                  [application.id]: event.target.value,
                                }))
                              }
                              placeholder="PC-002"
                              required
                            />
                          </label>
                          <label
                            className="flex flex-col text-[11px] font-medium text-slate-600"
                            htmlFor={`cert-amount-${application.id}`}
                          >
                            Certified ({currency})
                            <input
                              id={`cert-amount-${application.id}`}
                              type="number"
                              min="0"
                              max={application.claimed_amount}
                              step="0.01"
                              className="mt-0.5 min-h-8 w-28 rounded-sm border border-slate-300 px-2 text-sm text-ink"
                              value={
                                certificationAmounts[application.id] ??
                                application.claimed_amount
                              }
                              onChange={(event) =>
                                setCertificationAmounts((values) => ({
                                  ...values,
                                  [application.id]: event.target.value,
                                }))
                              }
                              required
                            />
                          </label>
                          <label
                            className="flex flex-col text-[11px] font-medium text-slate-600"
                            htmlFor={`cert-retention-${application.id}`}
                          >
                            Retention (auto {retentionPercentage}%)
                            <input
                              id={`cert-retention-${application.id}`}
                              type="number"
                              min="0"
                              step="0.01"
                              placeholder="Auto"
                              className="mt-0.5 min-h-8 w-24 rounded-sm border border-slate-300 px-2 text-sm text-ink"
                              value={retentionAmounts[application.id] ?? ''}
                              onChange={(event) =>
                                setRetentionAmounts((values) => ({
                                  ...values,
                                  [application.id]: event.target.value,
                                }))
                              }
                            />
                          </label>
                          <button className="button-primary min-h-8 px-2">
                            Certify
                          </button>
                          <button
                            type="button"
                            className="button-secondary min-h-8 px-2"
                            onClick={() =>
                              actionMutation.mutate({
                                method: 'patch',
                                path: `/api/projects/${projectId}/payment-applications/${application.id}`,
                                section: 'payments',
                                payload: { status: 'rejected' },
                              })
                            }
                          >
                            Reject
                          </button>
                        </form>
                      </div>
                    )}
                    {certificate && isMainContractor && certificate.status === 'issued' && (
                      <div className="flex flex-col gap-1">
                      <form
                        className="flex gap-1"
                        onSubmit={(event) => {
                          event.preventDefault()
                          actionMutation.mutate({
                            method: 'patch',
                            path: `/api/projects/${projectId}/payment-certificates/${certificate.id}`,
                            payload: {
                              status: 'paid_tracked',
                              payment_status_reference:
                                paymentReferences[certificate.id],
                            },
                          })
                        }}
                      >
                        <label
                          className="sr-only"
                          htmlFor={`payment-ref-${certificate.id}`}
                        >
                          Payment reference for {certificate.certificate_number}
                        </label>
                        <input
                          id={`payment-ref-${certificate.id}`}
                          className="min-h-8 w-32 rounded-sm border border-slate-300 px-2"
                          value={paymentReferences[certificate.id] ?? ''}
                          onChange={(event) =>
                            setPaymentReferences((values) => ({
                              ...values,
                              [certificate.id]: event.target.value,
                            }))
                          }
                          placeholder="Payment reference"
                          required
                        />
                        <button className="button-secondary min-h-8 px-2">
                          Track paid
                        </button>
                      </form>
                      <button
                        type="button"
                        className="button-secondary min-h-8 px-2"
                        onClick={() =>
                          actionMutation.mutate({
                            method: 'patch',
                            path: `/api/projects/${projectId}/payment-certificates/${certificate.id}`,
                            payload: { status: 'disputed' },
                          })
                        }
                      >
                        Dispute certificate
                      </button>
                      </div>
                    )}
                  </td>
                </tr>
              )
            })
          ) : (
            <tr>
              <td colSpan={7} className="px-3 py-4 text-sm text-muted">
                No payment applications have been submitted.
              </td>
            </tr>
          )}
        </RegisterTable>

        {canPropose && (
          <form
            onSubmit={submitApplication}
            className="grid gap-3 border border-slate-300 bg-white p-4 sm:grid-cols-2 print:hidden"
            aria-label="Submit a payment application"
          >
            <h4 className="sm:col-span-2 text-sm font-bold text-ink">
              Submit payment application
            </h4>
            <label className="field">
              <span>Application number</span>
              <input
                value={applicationNumber}
                onChange={(event) => setApplicationNumber(event.target.value)}
                maxLength={50}
                required
              />
            </label>
            <label className="field">
              <span>Claimed amount ({currency})</span>
              <input
                type="number"
                min="0"
                step="0.01"
                value={applicationAmount}
                onChange={(event) => setApplicationAmount(event.target.value)}
                required
              />
            </label>
            <label className="field">
              <span>Period start</span>
              <input
                type="date"
                value={periodStart}
                onChange={(event) => setPeriodStart(event.target.value)}
                required
              />
            </label>
            <label className="field">
              <span>Period end</span>
              <input
                type="date"
                value={periodEnd}
                onChange={(event) => setPeriodEnd(event.target.value)}
                required
              />
            </label>
            <div className="space-y-2 sm:col-span-2">
              {sectionErrors.payments && (
                <p className="form-error" role="alert">
                  <span aria-hidden="true">!</span>
                  {sectionErrors.payments}
                </p>
              )}
              <button className="button-primary" disabled={actionMutation.isPending}>
                Submit application
              </button>
            </div>
          </form>
        )}
      </section>
    </section>
  )
}
