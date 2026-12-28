import { useState, type FormEvent } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import {
  ArrowLeft,
  Archive,
  BriefcaseBusiness,
  Check,
  Download,
  ExternalLink,
  FilePlus2,
  FileText,
  MessageSquareText,
  Plus,
  RotateCcw,
  Send,
  Settings2,
  Trash2,
  UserPlus,
  X,
} from 'lucide-react'
import { Link, useParams } from 'react-router-dom'

import { apiClient, getApiErrorMessage } from '../api/client'
import { useAuth } from '../auth/useAuth'
import { StatusBadge } from '../components/StatusBadge'
import { CommercialChainPanel } from '../components/CommercialChainPanel'
import { downloadCommercialRegisterCsv } from '../utils/commercialCsv'
import type {
  CommercialRecord,
  CommercialStage,
  CommercialStatus,
  CreatedProjectInvitation,
  Document,
  ProjectDetail,
  ProjectInvitation,
  ProjectMember,
  ProjectRole,
  ProjectStatus,
  RFI,
} from '../api/types'

const commercialStageLabels: Record<CommercialStage, string> = {
  instruction: 'Instruction',
  variation: 'Variation',
  payment_application: 'Payment application',
  certificate: 'Certificate',
  payment: 'Payment',
}

function formatDate(value: string) {
  return new Intl.DateTimeFormat(undefined, {
    dateStyle: 'medium',
  }).format(new Date(value))
}

export function ProjectDetailPage() {
  const { projectId } = useParams<{ projectId: string }>()
  const { user } = useAuth()
  const queryClient = useQueryClient()
  const [title, setTitle] = useState('')
  const [fileUrl, setFileUrl] = useState('')
  const [documentError, setDocumentError] = useState('')
  const [rfiDocumentId, setRfiDocumentId] = useState('')
  const [rfiTitle, setRfiTitle] = useState('')
  const [rfiDescription, setRfiDescription] = useState('')
  const [rfiError, setRfiError] = useState('')
  const [rfiResponses, setRfiResponses] = useState<Record<string, string>>({})
  const [revisionDocumentId, setRevisionDocumentId] = useState('')
  const [revisionTitle, setRevisionTitle] = useState('')
  const [revisionFileUrl, setRevisionFileUrl] = useState('')
  const [documentActionError, setDocumentActionError] = useState('')
  const [teamError, setTeamError] = useState('')
  const [inviteEmail, setInviteEmail] = useState('')
  const [inviteRole, setInviteRole] = useState<ProjectRole>('subcontractor')
  const [createdInvitation, setCreatedInvitation] =
    useState<CreatedProjectInvitation | null>(null)
  const [commercialStage, setCommercialStage] =
    useState<CommercialStage>('instruction')
  const [commercialPredecessor, setCommercialPredecessor] = useState('')
  const [commercialTitle, setCommercialTitle] = useState('')
  const [commercialDescription, setCommercialDescription] = useState('')
  const [commercialAmount, setCommercialAmount] = useState('')
  const [commercialDueDate, setCommercialDueDate] = useState('')
  const [commercialError, setCommercialError] = useState('')
  const [paymentReferences, setPaymentReferences] = useState<
    Record<string, string>
  >({})
  const [isSettingsOpen, setIsSettingsOpen] = useState(false)
  const [editName, setEditName] = useState('')
  const [editReference, setEditReference] = useState('')
  const [editStatus, setEditStatus] = useState<ProjectStatus>('active')
  const [editContractSum, setEditContractSum] = useState('')
  const [editRetention, setEditRetention] = useState('')
  const [editCurrency, setEditCurrency] = useState('ZAR')
  const [settingsError, setSettingsError] = useState('')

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

  const isMainContractor =
    projectQuery.data?.role === 'main_contractor'
  const isProjectAdmin = ['main_contractor', 'client'].includes(
    projectQuery.data?.role ?? '',
  )
  const canManageDocuments = [
    'main_contractor',
    'quantity_surveyor',
    'consultant',
    'principal_agent',
  ].includes(projectQuery.data?.role ?? '')
  const canRespondToRfi = [
    'main_contractor',
    'quantity_surveyor',
    'consultant',
    'principal_agent',
  ].includes(projectQuery.data?.role ?? '')
  const canCloseRfi = ['main_contractor', 'principal_agent'].includes(
    projectQuery.data?.role ?? '',
  )
  const selectedCommercialStage: CommercialStage =
    !isMainContractor &&
    commercialStage !== 'variation' &&
    commercialStage !== 'payment_application'
      ? 'variation'
      : commercialStage

  const membersQuery = useQuery({
    queryKey: ['project-members', projectId],
    enabled: Boolean(projectId),
    queryFn: async () => {
      const { data } = await apiClient.get<ProjectMember[]>(
        `/api/projects/${projectId}/members`,
      )
      return data
    },
  })

  const invitationsQuery = useQuery({
    queryKey: ['project-invitations', projectId],
    enabled: Boolean(projectId && isProjectAdmin),
    queryFn: async () => {
      const { data } = await apiClient.get<ProjectInvitation[]>(
        `/api/projects/${projectId}/invitations`,
      )
      return data
    },
  })

  const updateProjectSettings = useMutation({
    mutationFn: async (payload: {
      name: string
      reference: string
      status: ProjectStatus
      original_contract_sum: string
      retention_percentage: string
      currency: string
    }) => {
      await apiClient.patch(`/api/projects/${projectId}`, payload)
    },
    onSuccess: async () => {
      setSettingsError('')
      setIsSettingsOpen(false)
      await Promise.all([
        queryClient.invalidateQueries({ queryKey: ['project', projectId] }),
        queryClient.invalidateQueries({ queryKey: ['projects'] }),
        queryClient.invalidateQueries({
          queryKey: ['commercial-chain', projectId],
        }),
      ])
    },
    onError: (error: unknown) => setSettingsError(getApiErrorMessage(error)),
  })

  const createDocument = useMutation({
    mutationFn: async (input: { title: string; file_url: string }) => {
      const { data } = await apiClient.post<Document>(
        `/api/projects/${projectId}/documents`,
        input,
      )
      return data
    },
    onSuccess: async () => {
      setTitle('')
      setFileUrl('')
      await queryClient.invalidateQueries({ queryKey: ['project', projectId] })
    },
    onError: (error: unknown) => setDocumentError(getApiErrorMessage(error)),
  })

  const createRevision = useMutation({
    mutationFn: async (input: {
      document_id: string
      title: string
      file_url: string
    }) => {
      await apiClient.post(
        `/api/projects/${projectId}/documents/${input.document_id}/revisions`,
        { title: input.title, file_url: input.file_url },
      )
    },
    onSuccess: async () => {
      setRevisionDocumentId('')
      setRevisionTitle('')
      setRevisionFileUrl('')
      await queryClient.invalidateQueries({ queryKey: ['project', projectId] })
    },
    onError: (error: unknown) =>
      setDocumentActionError(getApiErrorMessage(error)),
  })

  const changeDocumentArchiveState = useMutation({
    mutationFn: async (input: { document_id: string; restore: boolean }) => {
      const path = `/api/projects/${projectId}/documents/${input.document_id}`
      if (input.restore) {
        await apiClient.post(`${path}/restore`)
      } else {
        await apiClient.delete(path)
      }
    },
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: ['project', projectId] })
    },
    onError: (error: unknown) =>
      setDocumentActionError(getApiErrorMessage(error)),
  })

  const createRfi = useMutation({
    mutationFn: async (input: {
      document_id: string
      title: string
      description: string
    }) => {
      const { data } = await apiClient.post<RFI>(
        `/api/projects/${projectId}/rfis`,
        input,
      )
      return data
    },
    onSuccess: async () => {
      setRfiTitle('')
      setRfiDescription('')
      await queryClient.invalidateQueries({ queryKey: ['project', projectId] })
    },
    onError: (error: unknown) => setRfiError(getApiErrorMessage(error)),
  })

  const updateRfi = useMutation({
    mutationFn: async (input: {
      rfi_id: string
      response?: string
      status?: RFI['status']
      assigned_to_user_id?: string | null
    }) => {
      const { rfi_id, ...updates } = input
      const { data } = await apiClient.patch<RFI>(
        `/api/projects/${projectId}/rfis/${rfi_id}`,
        updates,
      )
      return data
    },
    onSuccess: async () => {
      setRfiResponses({})
      await queryClient.invalidateQueries({ queryKey: ['project', projectId] })
    },
    onError: (error: unknown) => setRfiError(getApiErrorMessage(error)),
  })

  const createInvitation = useMutation({
    mutationFn: async (input: { email: string; role: ProjectRole }) => {
      const { data } = await apiClient.post<CreatedProjectInvitation>(
        `/api/projects/${projectId}/invitations`,
        input,
      )
      return data
    },
    onSuccess: async (invitation) => {
      setCreatedInvitation(invitation)
      setInviteEmail('')
      setTeamError('')
      await queryClient.invalidateQueries({
        queryKey: ['project-invitations', projectId],
      })
    },
    onError: (error: unknown) => setTeamError(getApiErrorMessage(error)),
  })

  const revokeInvitation = useMutation({
    mutationFn: async (invitationId: string) => {
      await apiClient.delete(
        `/api/projects/${projectId}/invitations/${invitationId}`,
      )
    },
    onSuccess: async () => {
      await queryClient.invalidateQueries({
        queryKey: ['project-invitations', projectId],
      })
    },
    onError: (error: unknown) => setTeamError(getApiErrorMessage(error)),
  })

  const removeMember = useMutation({
    mutationFn: async (userId: string) => {
      await apiClient.delete(
        `/api/projects/${projectId}/members/${userId}`,
      )
    },
    onSuccess: async () => {
      await queryClient.invalidateQueries({
        queryKey: ['project-members', projectId],
      })
    },
    onError: (error: unknown) => setTeamError(getApiErrorMessage(error)),
  })

  const createCommercialRecord = useMutation({
    mutationFn: async (input: {
      stage: CommercialStage
      predecessor_id?: string
      title: string
      description: string
      amount?: string
      currency: string
      due_date?: string
    }) => {
      const { data } = await apiClient.post<CommercialRecord>(
        `/api/projects/${projectId}/commercial-records`,
        input,
      )
      return data
    },
    onSuccess: async () => {
      setCommercialTitle('')
      setCommercialDescription('')
      setCommercialAmount('')
      setCommercialDueDate('')
      setCommercialPredecessor('')
      setCommercialError('')
      await queryClient.invalidateQueries({ queryKey: ['project', projectId] })
    },
    onError: (error: unknown) =>
      setCommercialError(getApiErrorMessage(error)),
  })

  const updateCommercialRecord = useMutation({
    mutationFn: async (input: {
      record_id: string
      status: CommercialStatus
      payment_reference?: string
    }) => {
      const { record_id, ...updates } = input
      await apiClient.patch(
        `/api/projects/${projectId}/commercial-records/${record_id}`,
        updates,
      )
    },
    onSuccess: async () => {
      setCommercialError('')
      await queryClient.invalidateQueries({ queryKey: ['project', projectId] })
    },
    onError: (error: unknown) =>
      setCommercialError(getApiErrorMessage(error)),
  })

  const stagePredecessors: Record<
    CommercialStage,
    { stage: CommercialStage; status: CommercialStatus } | null
  > = {
    instruction: null,
    variation: { stage: 'instruction', status: 'issued' },
    payment_application: { stage: 'variation', status: 'approved' },
    certificate: { stage: 'payment_application', status: 'approved' },
    payment: { stage: 'certificate', status: 'issued' },
  }

  const matchingPredecessors =
    projectQuery.data?.commercial_records.filter((record) => {
      const required = stagePredecessors[selectedCommercialStage]
      return (
        required !== null &&
        record.stage === required.stage &&
        record.status === required.status
      )
    }) ?? []

  function handleDocumentSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setDocumentError('')
    createDocument.mutate({ title, file_url: fileUrl })
  }

  function handleRevisionSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setDocumentActionError('')
    createRevision.mutate({
      document_id: revisionDocumentId,
      title: revisionTitle,
      file_url: revisionFileUrl,
    })
  }

  function handleRfiSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setRfiError('')
    createRfi.mutate({
      document_id: rfiDocumentId,
      title: rfiTitle,
      description: rfiDescription,
    })
  }

  function handleInvitationSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setTeamError('')
    const normalized = inviteEmail.trim().toLowerCase()
    const existingPending = (invitationsQuery.data ?? []).find(
      (inv) => !inv.accepted_at && inv.email.toLowerCase() === normalized,
    )
    if (existingPending) {
      setTeamError(
        `An active invitation already exists for ${existingPending.email}. Use "Regenerate link" below if you need a new URL.`,
      )
      return
    }
    setCreatedInvitation(null)
    createInvitation.mutate({ email: inviteEmail, role: inviteRole })
  }

  function openProjectSettings(current: ProjectDetail) {
    setEditName(current.name)
    setEditReference(current.reference)
    setEditStatus(current.status)
    setEditContractSum(current.original_contract_sum)
    setEditRetention(current.retention_percentage)
    setEditCurrency(current.currency)
    setSettingsError('')
    setIsSettingsOpen(true)
  }

  function handleCommercialSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setCommercialError('')
    createCommercialRecord.mutate({
      stage: selectedCommercialStage,
      ...(commercialPredecessor
        ? { predecessor_id: commercialPredecessor }
        : {}),
      title: commercialTitle,
      description: commercialDescription,
      ...(commercialAmount ? { amount: commercialAmount } : {}),
      currency: 'ZAR',
      ...(commercialDueDate ? { due_date: commercialDueDate } : {}),
    })
  }

  if (projectQuery.isPending) {
    return (
      <p className="py-16 text-center text-sm text-muted" role="status">
        Loading project…
      </p>
    )
  }

  if (projectQuery.isError) {
    return (
      <div className="surface-card mx-auto max-w-xl px-6 py-12 text-center">
        <h1 className="font-serif text-lg font-semibold text-ink">Project unavailable</h1>
        <p className="mt-2 text-sm text-muted">
          {getApiErrorMessage(projectQuery.error)}
        </p>
        <Link to="/projects" className="button-secondary mx-auto mt-5">
          <ArrowLeft size={16} aria-hidden="true" />
          Back to projects
        </Link>
      </div>
    )
  }

  const project = projectQuery.data
  if (!project) return null
  const activeDocuments = project.documents.filter(
    (document) => document.status !== 'archived',
  )
  const hasMainContractor = (membersQuery.data ?? []).some(
    (member) => member.role === 'main_contractor',
  )

  return (
    <div className="min-w-0 space-y-7">
      <div>
        <Link
          to="/projects"
          className="inline-flex items-center gap-2 text-sm font-medium text-muted transition hover:text-brand-700"
        >
          <ArrowLeft size={16} aria-hidden="true" />
          All projects
        </Link>
        <div className="mt-5 flex flex-col justify-between gap-4 sm:flex-row sm:items-end">
          <div>
            <p className="eyebrow">
              Projects / <span>{project.reference}</span>
            </p>
            <h1 className="page-title mt-2">{project.name}</h1>
            <p className="mt-2 text-sm font-medium capitalize text-navy">
              Your project role: {project.role?.replaceAll('_', ' ') ?? 'member'}
            </p>
          </div>
          <div className="flex flex-wrap items-center gap-3">
            {isProjectAdmin && (
              <button
                type="button"
                className="button-secondary min-h-9 px-3"
                onClick={() => openProjectSettings(project)}
              >
                <Settings2 size={15} aria-hidden="true" />
                Project settings
              </button>
            )}
            <StatusBadge status={project.status} />
          </div>
        </div>
      </div>

      <CommercialChainPanel
        projectId={project.id}
        projectReference={project.reference}
        currency={project.currency}
        retentionPercentage={project.retention_percentage}
        role={project.role}
        currentUserId={user?.id}
        rfis={project.rfis}
        documents={project.documents}
      />

      {project.commercial_records.length > 0 && (
        <details className="surface-card p-5 sm:p-6 print:hidden">
        <summary className="cursor-pointer text-sm font-bold uppercase tracking-wide text-slate-600">
          Legacy commercial records (pre-governed workflow)
        </summary>
        <div className="pt-4">
        <div className="-mx-5 -mt-5 mb-4 flex items-start gap-3 border-b-2 border-navy bg-slate-100 px-5 py-4 sm:-mx-6 sm:-mt-6 sm:px-6">
          <div className="flex min-w-0 items-start gap-3">
            <span className="stat-icon bg-brand-50 text-brand-700">
              <BriefcaseBusiness size={19} aria-hidden="true" />
            </span>
            <div>
              <h2 className="card-title">Commercial workflow</h2>
              <p className="mt-1 text-sm leading-5 text-muted">
                Track instructions, variations, applications, certificates, and
                payments as linked project records.
              </p>
            </div>
          </div>
          <button
            type="button"
            className="button-secondary min-h-9 shrink-0 px-3"
            disabled={project.commercial_records.length === 0}
            onClick={() =>
              downloadCommercialRegisterCsv(
                project.commercial_records,
                project.reference,
              )
            }
          >
            <Download size={15} aria-hidden="true" />
            Export CSV
          </button>
        </div>

        {project.commercial_records.length > 0 ? (
          <ul className="mt-4 divide-y divide-slate-300 border-y border-slate-300">
            {project.commercial_records.map((record) => {
              const nextStatuses: {
                status: CommercialStatus
                label: string
              }[] = []
              if (
                record.stage === 'instruction' &&
                record.status === 'draft' &&
                isMainContractor
              ) {
                nextStatuses.push({ status: 'issued', label: 'Issue instruction' })
              }
              if (
                (record.stage === 'variation' ||
                  record.stage === 'payment_application') &&
                record.status === 'draft'
              ) {
                nextStatuses.push({ status: 'submitted', label: 'Submit' })
              }
              if (
                (record.stage === 'variation' ||
                  record.stage === 'payment_application') &&
                record.status === 'submitted' &&
                isMainContractor
              ) {
                nextStatuses.push(
                  { status: 'approved', label: 'Approve' },
                  { status: 'rejected', label: 'Reject' },
                )
              }
              if (
                record.stage === 'certificate' &&
                record.status === 'draft' &&
                isMainContractor
              ) {
                nextStatuses.push({
                  status: 'issued',
                  label: 'Issue certificate',
                })
              }
              if (
                record.stage === 'payment' &&
                record.status === 'draft' &&
                isMainContractor
              ) {
                nextStatuses.push({ status: 'paid', label: 'Mark paid' })
              }
              const predecessor = project.commercial_records.find(
                (item) => item.id === record.predecessor_id,
              )
              return (
                <li
                  key={record.id}
                  className="flex flex-col gap-3 px-3 py-3 sm:flex-row sm:items-center sm:justify-between"
                >
                  <div className="min-w-0">
                    <div className="flex flex-wrap items-center gap-2">
                      <p className="font-semibold text-ink">{record.title}</p>
                      <span className="rounded-sm border border-slate-300 bg-slate-100 px-2 py-1 text-[11px] font-bold uppercase tracking-wide text-slate-700">
                        {commercialStageLabels[record.stage]}
                      </span>
                      <StatusBadge status={record.status} />
                    </div>
                    <p className="mt-1 text-sm text-muted">
                      {record.description}
                    </p>
                    <p className="mt-1 text-xs text-muted">
                      {predecessor
                        ? `Linked to ${commercialStageLabels[predecessor.stage]}: ${predecessor.title}`
                        : 'Project instruction'}
                      {record.amount
                        ? ` · ${record.currency} ${Number(record.amount).toLocaleString(undefined, { minimumFractionDigits: 2 })}`
                        : ''}
                      {record.due_date ? ` · Due ${record.due_date}` : ''}
                      {record.payment_reference
                        ? ` · Payment reference ${record.payment_reference}`
                        : ''}
                      {record.paid_at
                        ? ` · Paid ${formatDate(record.paid_at)}`
                        : ''}
                    </p>
                  </div>
                  {(nextStatuses.length > 0 ||
                    (record.stage === 'payment' &&
                      record.status === 'draft' &&
                      isMainContractor)) && (
                    <div className="flex shrink-0 flex-col gap-2 sm:items-end">
                      {record.stage === 'payment' &&
                        record.status === 'draft' &&
                        isMainContractor && (
                          <label className="field">
                            <span className="text-xs font-medium text-slate-600">
                              Payment reference
                            </span>
                            <input
                              className="min-h-9 rounded-sm border border-slate-300 px-2.5 text-sm focus:border-navy focus:outline-none focus:ring-2 focus:ring-navy"
                              aria-label={`Payment reference for ${record.title}`}
                              value={paymentReferences[record.id] ?? ''}
                              onChange={(event) =>
                                setPaymentReferences((references) => ({
                                  ...references,
                                  [record.id]: event.target.value,
                                }))
                              }
                              maxLength={100}
                              required
                            />
                            <span className="text-xs text-muted">
                              Enter the transaction reference to record payment.
                            </span>
                          </label>
                        )}
                      <div className="flex flex-wrap gap-2">
                        {nextStatuses.map((next) => (
                          <button
                            key={next.status}
                            type="button"
                            className={
                              next.status === 'approved' ||
                              next.status === 'issued'
                                ? 'button-primary min-h-9 px-3 py-1.5'
                                : 'button-secondary min-h-9 px-3 py-1.5'
                            }
                            disabled={
                              updateCommercialRecord.isPending ||
                              (next.status === 'paid' &&
                                !paymentReferences[record.id]?.trim())
                            }
                            onClick={() =>
                              updateCommercialRecord.mutate({
                                record_id: record.id,
                                status: next.status,
                                ...(next.status === 'paid'
                                  ? {
                                      payment_reference:
                                        paymentReferences[record.id]?.trim(),
                                    }
                                  : {}),
                              })
                            }
                          >
                            {next.status === 'approved' && (
                              <Check size={15} aria-hidden="true" />
                            )}
                            {next.label}
                          </button>
                        ))}
                      </div>
                    </div>
                  )}
                </li>
              )
            })}
          </ul>
        ) : (
          <p className="mt-5 rounded-sm border border-slate-300 bg-slate-50 px-4 py-3 text-sm text-muted">
            No commercial records yet. Start with a project instruction.
          </p>
        )}

        <form
          onSubmit={handleCommercialSubmit}
          className="mt-5 grid gap-4 rounded-sm border border-slate-300 p-4 sm:grid-cols-2"
        >
          <div className="field">
            <label htmlFor="commercial-stage">Record type</label>
            <select
              id="commercial-stage"
              value={selectedCommercialStage}
              onChange={(event) => {
                setCommercialStage(event.target.value as CommercialStage)
                setCommercialPredecessor('')
              }}
            >
              {(Object.keys(commercialStageLabels) as CommercialStage[])
                .filter(
                  (stage) =>
                    isMainContractor ||
                    stage === 'variation' ||
                    stage === 'payment_application',
                )
                .map((stage) => (
                  <option key={stage} value={stage}>
                    {commercialStageLabels[stage]}
                  </option>
                ))}
            </select>
          </div>
          {stagePredecessors[selectedCommercialStage] && (
            <div className="field">
              <label htmlFor="commercial-predecessor">
                Related{' '}
                {commercialStageLabels[
                  stagePredecessors[selectedCommercialStage]!.stage
                ].toLowerCase()}
              </label>
              <select
                id="commercial-predecessor"
                value={commercialPredecessor}
                onChange={(event) =>
                  setCommercialPredecessor(event.target.value)
                }
                required
              >
                <option value="">Select a linked record</option>
                {matchingPredecessors.map((record) => (
                  <option key={record.id} value={record.id}>
                    {record.title}
                  </option>
                ))}
              </select>
              {matchingPredecessors.length === 0 && (
                <p className="field-hint">
                  Create the required earlier stage and move it to the required
                  status first.
                </p>
              )}
            </div>
          )}
          <div className="field">
            <label htmlFor="commercial-title">Record title</label>
            <input
              id="commercial-title"
              value={commercialTitle}
              onChange={(event) => setCommercialTitle(event.target.value)}
              maxLength={200}
              required
            />
          </div>
          <div className="field">
            <label htmlFor="commercial-amount">
              Amount (ZAR{selectedCommercialStage === 'instruction' ? ', optional' : ''})
            </label>
            <input
              id="commercial-amount"
              type="number"
              min="0.01"
              step="0.01"
              value={commercialAmount}
              onChange={(event) => setCommercialAmount(event.target.value)}
              required={selectedCommercialStage !== 'instruction'}
            />
          </div>
          <div className="field sm:col-span-2">
            <label htmlFor="commercial-description">Details</label>
            <textarea
              id="commercial-description"
              rows={2}
              value={commercialDescription}
              onChange={(event) => setCommercialDescription(event.target.value)}
              maxLength={10_000}
              required
            />
          </div>
          {(selectedCommercialStage === 'payment_application' ||
            selectedCommercialStage === 'payment') && (
            <div className="field">
              <label htmlFor="commercial-due-date">Due date (optional)</label>
              <input
                id="commercial-due-date"
                type="date"
                value={commercialDueDate}
                onChange={(event) => setCommercialDueDate(event.target.value)}
              />
            </div>
          )}
          {commercialError && (
            <p className="form-error sm:col-span-2" role="alert">
              <span aria-hidden="true">!</span>
              {commercialError}
            </p>
          )}
          <div className="sm:col-span-2 sm:text-right">
            <button
              type="submit"
              className="button-primary w-full sm:w-auto"
              disabled={
                createCommercialRecord.isPending ||
                Boolean(stagePredecessors[selectedCommercialStage]) &&
                  matchingPredecessors.length === 0
              }
            >
              <Plus size={16} aria-hidden="true" />
              {createCommercialRecord.isPending
                ? 'Saving record…'
                : `Add ${commercialStageLabels[selectedCommercialStage].toLowerCase()}`}
            </button>
          </div>
        </form>
        </div>
      </details>
      )}

      <div className="grid gap-6 xl:grid-cols-[minmax(0,1.3fr)_minmax(300px,0.7fr)]">
        <div className="min-w-0 space-y-6">
          <section id="section-documents" className="surface-card overflow-hidden">
            <div className="card-header flex items-start justify-between gap-4 px-5 py-4 sm:px-6">
              <div className="flex items-start gap-3">
                <span className="stat-icon bg-brand-50 text-brand-700">
                  <FileText size={19} aria-hidden="true" />
                </span>
                <div>
                  <h2 className="card-title">Project documents</h2>
                  <p className="mt-1 text-sm text-muted">
                    Current project files and their revisions.
                  </p>
                </div>
              </div>
              <span className="count-badge">{project.documents.length}</span>
            </div>
              {documentActionError && (
                <p className="form-error m-5" role="alert">
                  <span aria-hidden="true">!</span>
                  {documentActionError}
                </p>
              )}

            {project.documents.length === 0 ? (
              <div className="px-6 py-9 text-center">
                <FilePlus2
                  className="mx-auto text-slate-300"
                  size={28}
                  aria-hidden="true"
                />
                <p className="mt-3 text-sm font-medium text-ink">
                  No documents yet
                </p>
                <p className="mt-1 text-sm text-muted">
                  Add the first project document using the form.
                </p>
              </div>
            ) : (
              <ul className="divide-y divide-slate-300">
                {project.documents.map((document) => (
                  <li key={document.id} className="px-5 py-3 sm:px-6">
                    <div className="flex items-center gap-3">
                      <span className="grid size-10 shrink-0 place-items-center rounded-sm border border-slate-300 bg-slate-100 text-slate-700">
                        <FileText size={18} aria-hidden="true" />
                      </span>
                      <div className="min-w-0 flex-1">
                        <p className="truncate text-sm font-semibold text-ink">
                          {document.title}
                        </p>
                        <p className="mt-1 text-xs text-muted">
                          Rev {document.revision}.0 · Added{' '}
                          {formatDate(document.created_at)}
                          {document.originating_tenant_name
                            ? ` · Issued by ${document.originating_tenant_name}`
                            : ''}
                        </p>
                      </div>
                      <StatusBadge
                        status={document.status}
                        label={
                          document.status === 'current'
                            ? 'Current'
                            : document.status
                        }
                      />
                      <a
                        href={document.file_url}
                        target="_blank"
                        rel="noreferrer"
                        className="icon-button shrink-0"
                        aria-label={`Open ${document.title}`}
                      >
                        <ExternalLink size={16} aria-hidden="true" />
                      </a>
                      {canManageDocuments && document.status === 'archived' ? (
                        <button
                          type="button"
                          className="icon-button shrink-0"
                          aria-label={`Restore ${document.title}`}
                          disabled={changeDocumentArchiveState.isPending}
                          onClick={() =>
                            changeDocumentArchiveState.mutate({
                              document_id: document.id,
                              restore: true,
                            })
                          }
                        >
                          <RotateCcw size={16} aria-hidden="true" />
                        </button>
                      ) : canManageDocuments ? (
                        <>
                          <button
                            type="button"
                            className="icon-button shrink-0"
                            aria-label={`Add revision to ${document.title}`}
                            onClick={() => {
                              setDocumentActionError('')
                              setRevisionDocumentId(
                                revisionDocumentId === document.id
                                  ? ''
                                  : document.id,
                              )
                              setRevisionTitle(document.title)
                              setRevisionFileUrl(document.file_url)
                            }}
                          >
                            <Plus size={16} aria-hidden="true" />
                          </button>
                          <button
                            type="button"
                            className="icon-button shrink-0 text-red-600 hover:bg-red-50 hover:text-red-700"
                            aria-label={`Archive ${document.title}`}
                            disabled={changeDocumentArchiveState.isPending}
                            onClick={() =>
                              changeDocumentArchiveState.mutate({
                                document_id: document.id,
                                restore: false,
                              })
                            }
                          >
                            <Archive size={16} aria-hidden="true" />
                          </button>
                        </>
                      ) : null}
                    </div>
                    <details className="ml-[52px] mt-3 text-xs text-muted">
                      <summary className="w-fit cursor-pointer font-medium text-navy">
                        Revision history ({document.revision_history.length})
                      </summary>
                      <ul className="mt-2 space-y-2 border-l border-slate-200 pl-3">
                        {document.revision_history.map((revision) => (
                          <li
                            key={revision.id}
                            className="flex flex-wrap items-center justify-between gap-2"
                          >
                            <span>
                              Revision {revision.revision}: {revision.title} ·{' '}
                              {formatDate(revision.created_at)} ·{' '}
                              {revision.revision === document.revision
                                ? 'Current'
                                : 'Superseded'}
                            </span>
                            <a
                              className="font-medium text-navy hover:text-navy-dark"
                              href={revision.file_url}
                              target="_blank"
                              rel="noreferrer"
                            >
                              Open revision
                            </a>
                          </li>
                        ))}
                      </ul>
                    </details>
                    {revisionDocumentId === document.id && (
                      <form
                        onSubmit={handleRevisionSubmit}
                        className="ml-[52px] mt-4 grid gap-3 rounded-sm border border-slate-300 bg-slate-50 p-4 sm:grid-cols-2"
                      >
                        <div className="field">
                          <label htmlFor={`revision-title-${document.id}`}>
                            Updated document title
                          </label>
                          <input
                            id={`revision-title-${document.id}`}
                            value={revisionTitle}
                            onChange={(event) =>
                              setRevisionTitle(event.target.value)
                            }
                            maxLength={200}
                            required
                          />
                        </div>
                        <div className="field">
                          <label htmlFor={`revision-url-${document.id}`}>
                            New revision URL
                          </label>
                          <input
                            id={`revision-url-${document.id}`}
                            type="url"
                            value={revisionFileUrl}
                            onChange={(event) =>
                              setRevisionFileUrl(event.target.value)
                            }
                            required
                          />
                        </div>
                        <div className="flex gap-2 sm:col-span-2 sm:justify-end">
                          <button
                            type="button"
                            className="button-secondary min-h-9"
                            onClick={() => setRevisionDocumentId('')}
                          >
                            Cancel
                          </button>
                          <button
                            type="submit"
                            className="button-primary min-h-9"
                            disabled={createRevision.isPending}
                          >
                            {createRevision.isPending
                              ? 'Saving…'
                              : 'Save revision'}
                          </button>
                        </div>
                      </form>
                    )}
                  </li>
                ))}
              </ul>
            )}
          </section>

          <section id="section-rfis" className="surface-card overflow-hidden">
            <div className="card-header flex items-start justify-between gap-4 px-5 py-4 sm:px-6">
              <div className="flex items-start gap-3">
                <span className="stat-icon bg-violet-50 text-violet-700">
                  <MessageSquareText size={19} aria-hidden="true" />
                </span>
                <div>
                  <h2 className="card-title">
                    Requests for information
                  </h2>
                  <p className="mt-1 text-sm text-muted">
                    Questions connected to this project’s documents.
                  </p>
                </div>
              </div>
              <span className="count-badge">{project.rfis.length}</span>
            </div>

            {project.rfis.length === 0 ? (
              <div className="px-6 py-9 text-center">
                <MessageSquareText
                  className="mx-auto text-slate-300"
                  size={27}
                  aria-hidden="true"
                />
                <p className="mt-3 text-sm font-medium text-ink">
                  No open questions
                </p>
                <p className="mt-1 text-sm text-muted">
                  Create an RFI to connect a project question to a drawing.
                </p>
              </div>
            ) : (
              <ul className="divide-y divide-slate-300">
                {project.rfis.map((rfi) => {
                  const document = project.documents.find(
                    (item) => item.id === rfi.document_id,
                  )
                  return (
                    <li key={rfi.id} className="px-5 py-4 sm:px-6">
                      <div className="flex items-start justify-between gap-3">
                        <div>
                          <p className="text-sm font-semibold text-ink">
                            {rfi.title}
                          </p>
                          <p className="mt-1 text-xs text-muted">
                            {document?.title ?? 'Project document'} ·{' '}
                            {formatDate(rfi.created_at)}
                          </p>
                        </div>
                        <StatusBadge status={rfi.status} />
                      </div>
                      <p className="mt-3 whitespace-pre-wrap text-sm leading-6 text-slate-600">
                        {rfi.description}
                      </p>
                      {rfi.response && (
                        <div className="mt-3 rounded-sm border border-slate-300 bg-slate-50 px-4 py-3">
                          <p className="text-xs font-bold uppercase tracking-wide text-navy">
                            Response
                          </p>
                          <p className="mt-1 whitespace-pre-wrap text-sm leading-6 text-slate-700">
                            {rfi.response}
                          </p>
                          {rfi.responded_at && (
                            <p className="mt-1 text-xs text-muted">
                              Responded {formatDate(rfi.responded_at)}
                            </p>
                          )}
                        </div>
                      )}
                      {rfi.assigned_to_user_id && (
                        <p className="mt-2 text-xs text-muted">
                          Assigned to{' '}
                          {(membersQuery.data ?? []).find(
                            (member) =>
                              member.user_id === rfi.assigned_to_user_id,
                          )?.email ?? 'Project member'}
                        </p>
                      )}
                      <div className="mt-3 flex flex-col gap-2 sm:flex-row sm:items-center">
                        {canRespondToRfi && <form
                          className="flex min-w-0 flex-1 gap-2"
                          onSubmit={(event) => {
                            event.preventDefault()
                            setRfiError('')
                            updateRfi.mutate({
                              rfi_id: rfi.id,
                              response: rfiResponses[rfi.id] ?? '',
                            })
                          }}
                        >
                          <label className="sr-only" htmlFor={`rfi-response-${rfi.id}`}>
                            Respond to {rfi.title}
                          </label>
                          <input
                            id={`rfi-response-${rfi.id}`}
                            className="min-h-10 min-w-0 flex-1 rounded-sm border border-slate-300 px-3 py-2 text-sm focus:border-navy focus:outline-none focus:ring-2 focus:ring-navy"
                            value={rfiResponses[rfi.id] ?? ''}
                            onChange={(event) =>
                              setRfiResponses((responses) => ({
                                ...responses,
                                [rfi.id]: event.target.value,
                              }))
                            }
                            placeholder="Write a response"
                            maxLength={10_000}
                            required
                          />
                          <button
                            type="submit"
                            className="button-secondary min-h-9 px-3"
                            disabled={updateRfi.isPending}
                          >
                            Respond
                          </button>
                        </form>}
                        {isMainContractor && (
                          <label className="field min-w-40">
                            <span className="sr-only">Assign {rfi.title}</span>
                            <select
                              aria-label={`Assign ${rfi.title}`}
                              className="min-h-9 rounded-sm border border-slate-300 bg-white px-2.5 text-sm focus:border-navy focus:outline-none focus:ring-2 focus:ring-navy"
                              value={rfi.assigned_to_user_id ?? ''}
                              disabled={updateRfi.isPending}
                              onChange={(event) =>
                                updateRfi.mutate({
                                  rfi_id: rfi.id,
                                  assigned_to_user_id:
                                    event.target.value || null,
                                })
                              }
                            >
                              <option value="">Unassigned</option>
                              {(membersQuery.data ?? []).map((member) => (
                                <option
                                  key={member.user_id}
                                  value={member.user_id}
                                >
                                  {member.email}
                                </option>
                              ))}
                            </select>
                          </label>
                        )}
                        {canCloseRfi && (
                          <div className="flex flex-col items-start gap-1 sm:items-end">
                            <button
                              type="button"
                              className="button-secondary min-h-9 px-3"
                              disabled={
                                updateRfi.isPending ||
                                (rfi.status === 'open' && !rfi.response)
                              }
                              onClick={() =>
                                updateRfi.mutate({
                                  rfi_id: rfi.id,
                                  status:
                                    rfi.status === 'open' ? 'closed' : 'open',
                                })
                              }
                            >
                              {rfi.status === 'open' ? 'Close RFI' : 'Reopen RFI'}
                            </button>
                            {rfi.status === 'open' && !rfi.response && (
                              <span className="text-[11px] text-muted">
                                Respond first to close
                              </span>
                            )}
                          </div>
                        )}
                      </div>
                    </li>
                  )
                })}
              </ul>
            )}
          </section>
        </div>

        <aside className="min-w-0 space-y-6">
          {canManageDocuments && <section className="surface-card p-5 sm:p-6">
          <div className="-mx-5 -mt-5 mb-5 flex items-start gap-3 border-b-2 border-navy bg-slate-100 px-5 py-4 sm:-mx-6 sm:-mt-6 sm:px-6">
              <span className="stat-icon bg-brand-50 text-brand-700">
                <Plus size={19} aria-hidden="true" />
              </span>
              <div>
                <h2 className="card-title">Add a document</h2>
                <p className="mt-1 text-sm leading-5 text-muted">
                  Save a document link to this project.
                </p>
              </div>
            </div>
            <form onSubmit={handleDocumentSubmit} className="mt-5 space-y-4">
              <div className="field">
                <label htmlFor="document-title">Document title</label>
                <input
                  id="document-title"
                  name="title"
                  value={title}
                  onChange={(event) => setTitle(event.target.value)}
                  maxLength={200}
                  required
                />
              </div>
              <div className="field">
                <label htmlFor="document-url">File URL</label>
                <input
                  id="document-url"
                  name="file_url"
                  type="url"
                  value={fileUrl}
                  onChange={(event) => setFileUrl(event.target.value)}
                  placeholder="https://files.example.com/drawing.pdf"
                  required
                />
                <p className="field-hint">
                  MVP demo: add a link to an existing file.
                </p>
              </div>
              {documentError && (
                <p className="form-error" role="alert">
                  <span aria-hidden="true">!</span>
                  {documentError}
                </p>
              )}
              <button
                type="submit"
                className="button-primary w-full"
                disabled={createDocument.isPending}
              >
                <FilePlus2 size={16} aria-hidden="true" />
                {createDocument.isPending ? 'Adding document…' : 'Add document'}
              </button>
            </form>
          </section>}

          {(project.role === 'main_contractor' ||
            project.role === 'subcontractor') && (
          <section className="surface-card p-5 sm:p-6">
            <div className="-mx-5 -mt-5 mb-5 flex items-start gap-3 border-b-2 border-navy bg-slate-100 px-5 py-4 sm:-mx-6 sm:-mt-6 sm:px-6">
              <span className="stat-icon bg-violet-50 text-violet-700">
                <MessageSquareText size={19} aria-hidden="true" />
              </span>
              <div>
                <h2 className="card-title">Raise an RFI</h2>
                <p className="mt-1 text-sm leading-5 text-muted">
                  Link a project question to a document.
                </p>
              </div>
            </div>
            <form onSubmit={handleRfiSubmit} className="mt-5 space-y-4">
              <div className="field">
                <label htmlFor="rfi-document">Related document</label>
                <select
                  id="rfi-document"
                  name="document_id"
                  value={rfiDocumentId}
                  onChange={(event) => setRfiDocumentId(event.target.value)}
                  required
                  disabled={activeDocuments.length === 0}
                >
                  <option value="">Select a document</option>
                  {activeDocuments.map((document) => (
                    <option key={document.id} value={document.id}>
                      {document.title}
                    </option>
                  ))}
                </select>
              </div>
              <div className="field">
                <label htmlFor="rfi-title">Question title</label>
                <input
                  id="rfi-title"
                  name="title"
                  value={rfiTitle}
                  onChange={(event) => setRfiTitle(event.target.value)}
                  maxLength={200}
                  required
                />
              </div>
              <div className="field">
                <label htmlFor="rfi-description">Question details</label>
                <textarea
                  id="rfi-description"
                  name="description"
                  rows={3}
                  value={rfiDescription}
                  onChange={(event) => setRfiDescription(event.target.value)}
                  maxLength={10_000}
                  required
                />
              </div>
              {rfiError && (
                <p className="form-error" role="alert">
                  <span aria-hidden="true">!</span>
                  {rfiError}
                </p>
              )}
              <button
                type="submit"
                className="button-secondary w-full"
                disabled={
                  createRfi.isPending || activeDocuments.length === 0
                }
              >
                <Send size={15} aria-hidden="true" />
                {createRfi.isPending ? 'Sending…' : 'Submit RFI'}
              </button>
              {activeDocuments.length === 0 && (
                <p className="text-center text-xs text-muted">
                  Add a document before raising an RFI.
                </p>
              )}
            </form>
          </section>
          )}

          <section className="surface-card p-5 sm:p-6">
            <div className="-mx-5 -mt-5 mb-5 flex items-start gap-3 border-b-2 border-navy bg-slate-100 px-5 py-4 sm:-mx-6 sm:-mt-6 sm:px-6">
              <span className="stat-icon bg-brand-50 text-navy">
                <UserPlus size={19} aria-hidden="true" />
              </span>
              <div>
                <h2 className="card-title">Project team</h2>
                <p className="mt-1 text-sm leading-5 text-muted">
                  Members from participating organizations and their project roles.
                </p>
              </div>
            </div>

            {membersQuery.isPending ? (
              <p className="mt-4 text-sm text-muted" role="status">
                Loading project members…
              </p>
            ) : membersQuery.isError ? (
              <p className="mt-4 text-sm text-red-700" role="alert">
                {getApiErrorMessage(membersQuery.error)}
              </p>
            ) : (
              <ul className="mt-4 divide-y divide-slate-100">
                {(membersQuery.data ?? []).map((member) => (
                  <li
                    key={member.user_id}
                    className="flex items-center justify-between gap-3 py-3"
                  >
                    <div className="min-w-0">
                      <p className="truncate text-sm font-medium text-ink">
                        {member.email}
                        {member.user_id === user?.id ? ' (you)' : ''}
                      </p>
                      <p className="mt-0.5 text-xs capitalize text-muted">
                        {member.role.replaceAll('_', ' ')}
                      </p>
                    </div>
                    {isProjectAdmin &&
                      member.role !== 'main_contractor' &&
                      member.user_id !== user?.id && (
                        <button
                          type="button"
                          className="icon-button shrink-0 text-red-600 hover:bg-red-50 hover:text-red-700"
                          aria-label={`Remove ${member.email} from project`}
                          disabled={removeMember.isPending}
                          onClick={() => removeMember.mutate(member.user_id)}
                        >
                          <Trash2 size={16} aria-hidden="true" />
                        </button>
                      )}
                  </li>
                ))}
              </ul>
            )}

            {isProjectAdmin && (
              <>
                <form
                  onSubmit={handleInvitationSubmit}
                  className="mt-4 space-y-3 border-t border-slate-100 pt-4"
                >
                  <div className="field">
                    <label htmlFor="invite-email">Invite by work email</label>
                    <input
                      id="invite-email"
                      type="email"
                      autoComplete="email"
                      value={inviteEmail}
                      onChange={(event) => setInviteEmail(event.target.value)}
                      required
                    />
                  </div>
                  <div className="field">
                    <label htmlFor="invite-role">Project role</label>
                    <select
                      id="invite-role"
                      value={inviteRole}
                      onChange={(event) =>
                        setInviteRole(event.target.value as ProjectRole)
                      }
                    >
                      {!hasMainContractor && (
                        <option value="main_contractor">Main Contractor</option>
                      )}
                      <option value="subcontractor">Subcontractor</option>
                      <option value="consultant">Consultant</option>
                      <option value="principal_agent">Principal Agent</option>
                      <option value="quantity_surveyor">Quantity Surveyor</option>
                      <option value="client">Client</option>
                    </select>
                  </div>
                  {teamError && (
                    <p className="form-error" role="alert">
                      <span aria-hidden="true">!</span>
                      {teamError}
                    </p>
                  )}
                  <button
                    type="submit"
                    className="button-primary w-full"
                    disabled={createInvitation.isPending}
                  >
                    <UserPlus size={16} aria-hidden="true" />
                    {createInvitation.isPending
                      ? 'Creating invitation…'
                      : 'Create invitation link'}
                  </button>
                  <p className="text-xs leading-5 text-muted">
                    Share the one-time link with the invitee. It expires after
                    seven days.
                  </p>
                </form>

                {createdInvitation && (
                  <div className="mt-4 space-y-2 rounded-sm border border-slate-300 bg-slate-50 p-3">
                    <p className="text-sm font-semibold text-navy">
                      Invitation created for {createdInvitation.email}
                    </p>
                    <input
                      aria-label="Invitation link"
                      className="w-full rounded-sm border border-slate-300 bg-white px-2.5 py-2 text-xs text-slate-700 focus:border-navy focus:outline-none focus:ring-2 focus:ring-navy"
                      readOnly
                      value={`${globalThis.location.origin}/invitations/accept?token=${encodeURIComponent(createdInvitation.token)}`}
                      onFocus={(event) => event.currentTarget.select()}
                    />
                    <button
                      type="button"
                      className="text-xs font-bold uppercase tracking-wide text-navy hover:text-navy-dark"
                      onClick={async () => {
                        try {
                          await navigator.clipboard.writeText(
                            `${globalThis.location.origin}/invitations/accept?token=${encodeURIComponent(createdInvitation.token)}`,
                          )
                          setTeamError('')
                        } catch {
                          setTeamError(
                            'Clipboard access is unavailable. Select and copy the invitation link above.',
                          )
                        }
                      }}
                    >
                      Copy invitation link
                    </button>
                  </div>
                )}

                {(invitationsQuery.data ?? [])
                  .filter((invitation) => !invitation.accepted_at)
                  .map((invitation) => (
                    <div
                      key={invitation.id}
                      className="mt-3 flex items-center justify-between gap-3 rounded-sm border border-slate-300 bg-slate-50 px-3 py-2"
                    >
                      <div className="min-w-0">
                        <p className="truncate text-sm font-medium text-ink">
                          {invitation.email}
                        </p>
                        <p className="text-xs capitalize text-muted">
                          {invitation.role.replaceAll('_', ' ')} · expires{' '}
                          {formatDate(invitation.expires_at)}
                        </p>
                      </div>
                      <div className="flex items-center gap-1.5">
                        <button
                          type="button"
                          className="button-secondary min-h-8 px-2"
                          disabled={createInvitation.isPending}
                          onClick={() =>
                            createInvitation.mutate({
                              email: invitation.email,
                              role: invitation.role,
                            })
                          }
                        >
                          Regenerate link
                        </button>
                        <button
                          type="button"
                          className="icon-button shrink-0"
                          aria-label={`Revoke invitation for ${invitation.email}`}
                          disabled={revokeInvitation.isPending}
                          onClick={() => {
                            revokeInvitation.mutate(invitation.id)
                            if (createdInvitation?.id === invitation.id) {
                              setCreatedInvitation(null)
                            }
                          }}
                        >
                          <Trash2 size={15} aria-hidden="true" />
                        </button>
                      </div>
                    </div>
                  ))}
              </>
            )}
          </section>
        </aside>
      </div>

      {isSettingsOpen && (
        <div
          className="modal-backdrop"
          onMouseDown={(event) => {
            if (event.target === event.currentTarget) setIsSettingsOpen(false)
          }}
        >
          <section
            className="modal-card"
            role="dialog"
            aria-modal="true"
            aria-labelledby="project-settings-title"
          >
            <div className="flex items-start justify-between gap-4">
              <div>
                <p className="eyebrow">Contract administration</p>
                <h2
                  id="project-settings-title"
                  className="mt-2 font-serif text-xl font-semibold text-ink"
                >
                  Project settings
                </h2>
              </div>
              <button
                type="button"
                className="icon-button -mr-1 -mt-1"
                aria-label="Close settings dialog"
                onClick={() => setIsSettingsOpen(false)}
              >
                <X size={18} aria-hidden="true" />
              </button>
            </div>
            <form
              onSubmit={(event) => {
                event.preventDefault()
                setSettingsError('')
                updateProjectSettings.mutate({
                  name: editName,
                  reference: editReference,
                  status: editStatus,
                  original_contract_sum: editContractSum || '0',
                  retention_percentage: editRetention || '0',
                  currency: editCurrency,
                })
              }}
              className="mt-5 space-y-4"
            >
              <div className="field">
                <label htmlFor="edit-project-name">Project name</label>
                <input
                  id="edit-project-name"
                  value={editName}
                  onChange={(event) => setEditName(event.target.value)}
                  maxLength={200}
                  required
                />
              </div>
              <div className="grid gap-4 sm:grid-cols-2">
                <div className="field">
                  <label htmlFor="edit-project-reference">Reference</label>
                  <input
                    id="edit-project-reference"
                    value={editReference}
                    onChange={(event) => setEditReference(event.target.value)}
                    maxLength={100}
                    required
                  />
                </div>
                <div className="field">
                  <label htmlFor="edit-project-status">Project status</label>
                  <select
                    id="edit-project-status"
                    value={editStatus}
                    onChange={(event) =>
                      setEditStatus(event.target.value as ProjectStatus)
                    }
                  >
                    <option value="draft">Draft</option>
                    <option value="active">Active</option>
                    <option value="completed">Completed</option>
                    <option value="archived">Archived</option>
                  </select>
                </div>
              </div>
              <div className="grid gap-4 sm:grid-cols-3">
                <div className="field">
                  <label htmlFor="edit-project-currency">Currency</label>
                  <select
                    id="edit-project-currency"
                    value={editCurrency}
                    onChange={(event) => setEditCurrency(event.target.value)}
                  >
                    {['ZAR', 'LSL', 'USD', 'BWP', 'NAD', 'EUR', 'GBP'].map(
                      (code) => (
                        <option key={code} value={code}>
                          {code}
                        </option>
                      ),
                    )}
                  </select>
                </div>
                <div className="field">
                  <label htmlFor="edit-project-sum">Contract sum</label>
                  <input
                    id="edit-project-sum"
                    type="number"
                    min="0"
                    step="0.01"
                    value={editContractSum}
                    onChange={(event) => setEditContractSum(event.target.value)}
                    required
                  />
                </div>
                <div className="field">
                  <label htmlFor="edit-project-retention">Retention (%)</label>
                  <input
                    id="edit-project-retention"
                    type="number"
                    min="0"
                    max="100"
                    step="0.01"
                    value={editRetention}
                    onChange={(event) => setEditRetention(event.target.value)}
                    required
                  />
                </div>
              </div>
              {settingsError && (
                <p className="form-error" role="alert">
                  <span aria-hidden="true">!</span>
                  {settingsError}
                </p>
              )}
              <div className="flex flex-col-reverse gap-3 pt-2 sm:flex-row sm:justify-end">
                <button
                  type="button"
                  className="button-secondary"
                  onClick={() => setIsSettingsOpen(false)}
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  className="button-primary sm:w-auto"
                  disabled={updateProjectSettings.isPending}
                >
                  {updateProjectSettings.isPending ? 'Saving…' : 'Save settings'}
                </button>
              </div>
            </form>
          </section>
        </div>
      )}
    </div>
  )
}
